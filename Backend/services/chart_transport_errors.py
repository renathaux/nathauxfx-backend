"""HTTP-only handling for unadmitted chart reads; never grants capabilities."""
import re
from starlette.responses import JSONResponse

_PATHS = frozenset({'/chart/live-ticks', '/chart/smc-structure'})
_ORIGINS = frozenset({'https://www.nathauxfx.com', 'https://nathauxfx.com'})


class ChartTransportErrors:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get('type') != 'http' or scope.get('method') != 'GET' or scope.get('path') not in _PATHS:
            return await self.app(scope, receive, send)
        from startup_recovery.types import RecoveryError
        origin = next((v.decode('latin1') for k, v in scope.get('headers', []) if k.lower() == b'origin'), '')
        started = False

        async def chart_send(message):
            nonlocal started
            if message['type'] == 'http.response.start':
                started = True
                # Explicit origins are needed for credentialed browser requests;
                # a wildcard plus allow-credentials is rejected by browsers.
                headers = [(k, v) for k, v in message.get('headers', [])
                           if k.lower() not in {b'access-control-allow-origin', b'access-control-allow-credentials'}]
                if origin in _ORIGINS:
                    headers += [(b'access-control-allow-origin', origin.encode('latin1')),
                                (b'access-control-allow-credentials', b'true'), (b'vary', b'Origin')]
                message = {**message, 'headers': headers}
            await send(message)

        try:
            await self.app(scope, receive, chart_send)
        except RecoveryError as exc:
            if started:
                raise
            code = str(exc.code)
            if not re.fullmatch(r'(?:RECOVERY|CHECKPOINT)_[A-Z0-9_]{1,80}', code):
                code = 'RECOVERY_UNAVAILABLE'
            response = JSONResponse(
                {'ok': False, 'detail': 'CHART_DATA_NOT_ADMITTED', 'recovery_code': code, 'retryable': True},
                status_code=503, headers={'Cache-Control': 'no-store', 'Retry-After': '5'})
            await response(scope, receive, chart_send)


def install(app):
    if not getattr(app.state, 'chart_transport_errors_installed', False):
        app.add_middleware(ChartTransportErrors)
        app.state.chart_transport_errors_installed = True
