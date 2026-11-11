#!/usr/bin/env python3

"""A monitor that ingests messages published by a provider into elastic

This script will run on an ELK box as a daemon. It subscribes to a provider
and connects to elastic. It expects the data received to be strings in the
format "<tag>:<value,<tag>:<value>, ...". It converts these messages into
a dictionary and then pushes to elastic.

Examples:
    generate help string:
    $ groundtruth_monitor -h

    start as daemon, connecting to provider/elastic as specified by config.ini
    $ groundtruth_monitor  -d -c config.ini start

    stop daemon
    $ groundtruth_monitor -d stop

"""

import argparse
import os
import signal
import sys
import threading
import time
from configparser import ConfigParser, NoOptionError
from datetime import datetime, timezone

from elasticsearch import Elasticsearch, helpers
from loguru import logger

import pybennu.distributed.swig._Endpoint as E
from pybennu.distributed.subscriber import Subscriber
from pybennu.log import setup_logging
from pybennu.providers.utils.daemon import Daemon


class GroundTruthMonitor(Daemon, Subscriber):
    """Class to ingest messages from a provider into elasticsearch

    Subscribes to a provider via Subscriber and ingests messages
    into elasticsearch. The index is "ground_truth" and the doc type depends on the
    name of the tag appearing in the received message. These will correspond to the
    type of points available for systems. See self.__type() for a list of types.
    """

    # Points held while Elasticsearch is slow or down; the oldest are dropped first.
    MAX_PENDING = 100000
    # Seconds between attempts after a failed push: doubles up to the maximum.
    RETRY_MIN = 1
    RETRY_MAX = 30

    def __init__(self, args):
        """Initialize ES, Subscriber and Daemon

        Reads config.ini file for publish and Elasticsearch endpoints.
        Defaults: publish=udp://239.0.0.1:40000, Elasticsearch=127.0.0.1

        Args:
            args (argparse.Namespace): object that has command line args as members
        """
        config_file = (
            args.config_file if args.config_file else f"/etc/sceptre/{args.env}.ini"
        )
        if args.operation in (
            "start",
            "restart",
        ):  # only care about the config file when starting
            if os.path.exists(config_file):
                config_file = os.path.abspath(config_file)
            else:
                logger.error(
                    "The file {} does not exist - please provide a valid config file.",
                    config_file,
                )
                sys.exit(-1)

        config = ConfigParser()
        config.read(config_file)

        self.publish_endpoint = E.new_Endpoint()
        E.Endpoint_str_set(self.publish_endpoint, "udp://239.0.0.1:40000")
        elastic_ip = "127.0.0.1"
        self._filter = "/"

        if "power-groundtruth-monitor" in config.sections():
            try:
                E.Endpoint_str_set(
                    self.publish_endpoint,
                    config.get("power-groundtruth-monitor", "publish-endpoint").strip(),
                )
            except NoOptionError:
                logger.warning(
                    "publish-endpoint not found in the configuration file."
                    " Using default: {}",
                    E.Endpoint_str_get(self.publish_endpoint),
                )
            try:
                elastic_ip = config.get(
                    "power-groundtruth-monitor", "elasticsearch-ip"
                ).strip()
            except NoOptionError:
                logger.warning(
                    "elasticsearch-ip not found in the configuration file."
                    " Using default: {}",
                    elastic_ip,
                )
            try:
                self._filter = config.get("power-groundtruth-monitor", "filter").strip()
            except NoOptionError:
                logger.warning(
                    "filter not found in the configuration file. Using default: {}",
                    self._filter,
                )

        else:
            try:
                E.Endpoint_str_set(
                    self.publish_endpoint,
                    config.get("groundtruth-monitor", "publish-endpoint").strip(),
                )
            except NoOptionError:
                logger.warning(
                    "publish-endpoint not found in the configuration file."
                    " Using default: {}",
                    E.Endpoint_str_get(self.publish_endpoint),
                )
            try:
                elastic_ip = config.get(
                    "groundtruth-monitor", "elasticsearch-ip"
                ).strip()
            except NoOptionError:
                logger.warning(
                    "elasticsearch-ip not found in the configuration file."
                    " Using default: {}",
                    elastic_ip,
                )
            try:
                self._filter = config.get("groundtruth-monitor", "filter").strip()
            except NoOptionError:
                logger.warning(
                    "filter not found in the configuration file. Using default: {}",
                    self._filter,
                )

        self.__es = Elasticsearch(f"http://{elastic_ip}:9200")
        Subscriber.__init__(self, self.publish_endpoint)
        self.time_last_send = datetime.now(timezone.utc)
        Daemon.__init__(self, "/var/run/bennu-ground-truth-mon-%s.pid" % (args.env))

        # setup thread to deal with pushes to elastic
        self.__lock = threading.Lock()
        self.new_data = []  # used to store messages until it gets pushed to ES
        self.__publish_thread = threading.Thread(target=self.push_updates_to_elastic)
        self.__publish_thread.daemon = True
        self.__publish_thread.start()

    def _run(self):
        """Connect and listen to Provider and handle term signal

        This method gets called by the Daemon base class on start(). It calls the run()
        method of the Subscriber base class to start listening on the socket.
        """

        def handle_exit(signum, stack):
            """Exit cleanly when a term signal is received"""
            logger.info("Stopping ground truth monitor...")
            # raised inside the blocking recv in Subscriber.run, so it unwinds
            # (closing the pidfile via atexit) and exits with status 0
            sys.exit(0)

        signal.signal(signal.SIGINT, handle_exit)
        signal.signal(signal.SIGTERM, handle_exit)

        Subscriber.run(self)

    def _subscription_handler(self, message):
        """Receive Subscription message and ingest into Elasticsearch

        This method gets called by the Subscriber base class in its run()
        method when a message from a publisher is received.

        Ex message: "load-1_bus-101.mw:999.000,load-1_bus-101.active:true,"

        Args:
            message (str): published zmq message as a string
        """
        now = datetime.now(timezone.utc)
        self.__parse_filter()

        points = message.split(",")

        for point in points:
            if len(point) > 1:  # end of message may be empty
                message_dict = {}
                split = point.split(":")
                tag = split[0]
                value = split[1]
                if "alert" in tag or "batch" in tag:
                    # rate limit alert/batch points only; the rest of the
                    # message is still ingested
                    if (now - self.time_last_send).total_seconds() >= 30:
                        self.time_last_send = now
                    else:
                        continue

                message_dict["@timestamp"] = now
                message_dict["provider"] = E.Endpoint_str_get(self.publish_endpoint)
                tags = tag.split(".")
                if len(tags) == 2:
                    message_dict["device"] = tags[0]
                    message_dict["field"] = tags[1]
                else:
                    message_dict["device"] = tags[0]
                    message_dict["field"] = ""
                try:
                    message_dict["value"] = float(value)
                except:
                    message_dict["status"] = value

                # check that message is in filter
                if self.__filter_message(message_dict):
                    with self.__lock:
                        self.new_data.append(message_dict)
                        del self.new_data[: -self.MAX_PENDING]  # drop the oldest

    def __parse_filter(self):
        if getattr(self, "_parsed_filter", None) == self._filter:
            return  # unchanged since the last message: keep the parsed lists
        self._parsed_filter = self._filter
        filters = self._filter.split(" ")
        self.providers = []
        self.devices = []
        self.fields = []

        for f in filters:
            parsed = f.split("/")
            try:
                self.fields.append(parsed[3])
                self.devices.append(parsed[2])
                self.providers.append(parsed[1])
            except:
                self.fields.append("")
                self.devices.append("")
                self.providers.append("")

    def __filter_message(self, message_dict):
        in_filter = False
        for i in range(len(self.providers)):
            if (
                (self.providers[i] in message_dict["provider"])
                & (self.devices[i] in message_dict["device"])
                & (self.fields[i] in message_dict["field"])
            ):
                in_filter = True
        return in_filter

    def push_updates_to_elastic(self):
        delay = self.RETRY_MIN
        while True:
            if not self.new_data:
                time.sleep(0.5)
                continue
            with self.__lock:
                messages = list(self.new_data)
                self.new_data = []
            index = "bennu-" + datetime.now(timezone.utc).strftime("%Y.%m.%d")
            actions = [
                {
                    "_index": index,
                    "_id": self.__doc_id(message),
                    "type": "doc",
                    "_source": message,
                }
                for message in messages
            ]
            try:
                _, errors = helpers.bulk(
                    self.__es, actions, request_timeout=30, raise_on_error=False
                )
            except Exception:
                logger.exception("Bulk push to Elasticsearch failed, will retry")
                # put the batch back in front of what arrived meanwhile,
                # keeping the newest MAX_PENDING points
                with self.__lock:
                    self.new_data[:0] = messages
                    del self.new_data[: -self.MAX_PENDING]
                time.sleep(delay)
                delay = min(delay * 2, self.RETRY_MAX)
                continue
            delay = self.RETRY_MIN
            if errors:
                # rejected by Elasticsearch (e.g. mapping): retrying cannot help
                logger.error("{} documents rejected by Elasticsearch", len(errors))

    @staticmethod
    def __doc_id(message):
        """Deterministic doc ID, so a retried bulk overwrites what chunks it already
        indexed instead of duplicating them (e.g. bus-1~voltage~2017-02-02T12:01:53.123456)
        """
        return "~".join(
            (message["device"], message["field"], message["@timestamp"].isoformat())
        )

    def __generate_id(self, device):
        """Generate an elasticsearch doc ID

        The generated doc ID is the device name concatenated with the datetime

        Args:
            tag (str): The tag name for which to generate an elastic ID

        Returns:
            A doc ID string (e.g. bus-1~20170202_120153)
        """
        return device + "~" + datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")


def main():
    """Parse args and start GroundTruthMonitor as a daemon"""

    parser = argparse.ArgumentParser(description="SCEPTRE Ground Truth Monitor")
    parser.add_argument(
        "-c", "--config-file", dest="config_file", help="Config file to load (.ini)"
    )
    parser.add_argument(
        "-d",
        "--daemonize",
        dest="daemonize",
        action="store_true",
        help="Run as a daemon",
    )
    parser.add_argument(
        "-e",
        "--env",
        dest="env",
        default="bennu",
        help="Environment for daemon to run in",
    )
    parser.add_argument(
        "operation",
        metavar="OPERATION",
        type=str,
        choices=["start", "stop", "restart", "status"],
        help="Daemon operation - accepts any of these values: start, stop,\
                        restart, status",
    )

    args = parser.parse_args()
    setup_logging(
        "pybennu-groundtruth-monitor",
        file_by_default=args.operation in ("start", "restart"),
    )

    handle = GroundTruthMonitor(args)
    handle.subscription_handler = handle._subscription_handler
    if args.operation == "start":
        if args.daemonize:
            handle.start()
            pid = handle.get_pid()
            if not pid:
                logger.error("Unable to start as a daemon")
        else:
            handle._run()
    elif args.operation == "stop":
        handle.stop()
    elif args.operation == "restart":
        logger.info("Restarting daemon")
        pid = handle.get_pid()
        if not pid:
            logger.error("Daemon is not already running - cannot restart")
        else:
            handle.restart()
    elif args.operation == "status":
        print("Viewing daemon status")
        pid = handle.get_pid()
        if not pid:
            print("Daemon is not running")
        else:
            print("Daemon is running as PID %s" % (pid))
    sys.exit(0)


if __name__ == "__main__":
    main()
