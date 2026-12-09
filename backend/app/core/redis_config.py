import os
from urllib.parse import unquote
from arq.connections import RedisSettings

def redis_settings():
    settings = RedisSettings.from_dsn(os.environ.get('REDIS_URL','redis://localhost:6379'))
    if settings.username: settings.username = unquote(settings.username)
    if settings.password: settings.password = unquote(settings.password)
    settings.conn_timeout = 10
    if settings.ssl:
        settings.ssl_cert_reqs = 'required'
        settings.ssl_check_hostname = True
    return settings
