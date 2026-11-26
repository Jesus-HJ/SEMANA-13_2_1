import logging
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle
log = logging.getLogger('biblioteca.throttling')
class LogMixin:
    def allow_request(self,request,view):
        allowed = super().allow_request(request,view)
        if not allowed: log.warning('429 scope=%s path=%s user=%s',self.scope,request.path,getattr(request.user,'pk',None))
        return allowed
class LoggedAnonThrottle(LogMixin,AnonRateThrottle): pass
class LoggedUserThrottle(LogMixin,UserRateThrottle): pass
class BurstRateThrottle(LogMixin,UserRateThrottle): scope='burst'
