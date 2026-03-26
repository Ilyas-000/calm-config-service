from __future__ import annotations

import sys

from twisted.internet import reactor, defer
from twisted.python import log
from twisted.web.server import Site

from src import db, settings
from src.api import app


@defer.inlineCallbacks
def start():
    log.startLogging(sys.stdout)
    yield db.init_pool()
    log.msg(f"DB pool initialized, starting HTTP on port {settings.APP_PORT}")

    site = Site(app.resource())
    reactor.listenTCP(settings.APP_PORT, site)


def main():
    start()
    reactor.run()


if __name__ == "__main__":
    main()
