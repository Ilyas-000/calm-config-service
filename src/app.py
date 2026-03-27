import sys

from twisted.internet import reactor, defer
from twisted.python import log
from twisted.web.server import Site

from src.infrastructure import settings
from src.infrastructure.database import init_pool
from src.api.routes import app as klein_app


@defer.inlineCallbacks
def start():
    log.startLogging(sys.stdout)
    yield init_pool()
    log.msg("Starting HTTP server on port=%d" % settings.APP_PORT)
    site = Site(klein_app.resource())
    reactor.listenTCP(settings.APP_PORT, site)


def on_start_failed(failure):
    log.err(failure, "Failed to start application")
    reactor.stop()


def main():
    startup_deferred = start()
    startup_deferred.addErrback(on_start_failed)
    reactor.run()


if __name__ == "__main__":
    main()
