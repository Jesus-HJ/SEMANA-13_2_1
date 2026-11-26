import os
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent.parent
DEBUG = os.getenv('DJANGO_DEBUG', '1') == '1'
SECRET_KEY = os.getenv('DJANGO_SECRET_KEY', 'solo-desarrollo-no-usar-en-produccion' if DEBUG else '')
if not SECRET_KEY:
    raise RuntimeError('Defina DJANGO_SECRET_KEY')
ALLOWED_HOSTS = os.getenv('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',')
INSTALLED_APPS = ['django.contrib.admin','django.contrib.auth','django.contrib.contenttypes','django.contrib.sessions','django.contrib.messages','django.contrib.staticfiles','rest_framework','rest_framework.authtoken','django_filters','corsheaders','drf_spectacular','drf_spectacular_sidecar','biblioteca']
MIDDLEWARE = ['django.middleware.security.SecurityMiddleware','corsheaders.middleware.CorsMiddleware','django.contrib.sessions.middleware.SessionMiddleware','django.middleware.common.CommonMiddleware','django.middleware.csrf.CsrfViewMiddleware','django.contrib.auth.middleware.AuthenticationMiddleware','django.contrib.messages.middleware.MessageMiddleware','django.middleware.clickjacking.XFrameOptionsMiddleware']
ROOT_URLCONF = 'config.urls'
TEMPLATES = [{'BACKEND':'django.template.backends.django.DjangoTemplates','APP_DIRS':True,'OPTIONS':{'context_processors':['django.template.context_processors.request','django.contrib.auth.context_processors.auth','django.contrib.messages.context_processors.messages']}}]
WSGI_APPLICATION = 'config.wsgi.application'
DATABASES = {'default': {'ENGINE':'django.db.backends.sqlite3','NAME':BASE_DIR/'db.sqlite3'}}
if os.getenv('POSTGRES_DB'):
    DATABASES['default'] = {'ENGINE':'django.db.backends.postgresql','NAME':os.environ['POSTGRES_DB'],'USER':os.environ['POSTGRES_USER'],'PASSWORD':os.environ['POSTGRES_PASSWORD'],'HOST':os.getenv('POSTGRES_HOST','localhost'),'PORT':os.getenv('POSTGRES_PORT','5432'),'CONN_MAX_AGE':60}
CACHES = {'default': {'BACKEND':'django.core.cache.backends.locmem.LocMemCache'}}
if os.getenv('REDIS_URL'):
    CACHES['default'] = {'BACKEND':'django.core.cache.backends.redis.RedisCache','LOCATION':os.environ['REDIS_URL']}
LANGUAGE_CODE = 'es-pe'
TIME_ZONE = 'America/Lima'
USE_I18N = True
USE_TZ = True
STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR/'staticfiles'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
AUTH_PASSWORD_VALIDATORS = [{'NAME': 'django.contrib.auth.password_validation.'+n} for n in ['UserAttributeSimilarityValidator','MinimumLengthValidator','CommonPasswordValidator','NumericPasswordValidator']]
REST_FRAMEWORK = {
 'DEFAULT_AUTHENTICATION_CLASSES':['biblioteca.authentication.ExpiringTokenAuthentication','rest_framework.authentication.SessionAuthentication'],
 'DEFAULT_PERMISSION_CLASSES':['rest_framework.permissions.IsAuthenticated'],
 'DEFAULT_PAGINATION_CLASS':'rest_framework.pagination.PageNumberPagination','PAGE_SIZE':20,
 'DEFAULT_FILTER_BACKENDS':['django_filters.rest_framework.DjangoFilterBackend','rest_framework.filters.SearchFilter','rest_framework.filters.OrderingFilter'],
 'DEFAULT_THROTTLE_CLASSES':['biblioteca.throttles.LoggedAnonThrottle','biblioteca.throttles.LoggedUserThrottle','biblioteca.throttles.BurstRateThrottle'],
 'DEFAULT_THROTTLE_RATES':{'anon':'100/hour','user':'1000/hour','burst':'20/minute'},
 'DEFAULT_SCHEMA_CLASS':'drf_spectacular.openapi.AutoSchema',
}
TOKEN_TTL_HOURS = int(os.getenv('TOKEN_TTL_HOURS','24'))
SPECTACULAR_SETTINGS = {'TITLE':'API Biblioteca UNCP','DESCRIPTION':'Caso 1 - Catálogo, préstamos y usuarios. Autenticación Token.','VERSION':'1.0.0','OAS_VERSION':'3.0.3','SERVE_INCLUDE_SCHEMA':False,'ENUM_NAME_OVERRIDES':{'PerfilTipoEnum':[('estudiante','Estudiante'),('docente','Docente'),('investigador','Investigador'),('bibliotecario','Bibliotecario'),('admin','Administrador')],'SolicitudTipoEnum':[('reserva','Reserva'),('adquisicion','Adquisicion')]},'SWAGGER_UI_DIST':'SIDECAR','SWAGGER_UI_FAVICON_HREF':'SIDECAR','REDOC_DIST':'SIDECAR'}
CORS_ALLOWED_ORIGINS = ['https://campus.uncp.edu.pe','https://app-movil.uncp.edu.pe']
CORS_ALLOW_CREDENTIALS = True
CSRF_TRUSTED_ORIGINS = CORS_ALLOWED_ORIGINS
SECURE_SSL_REDIRECT = not DEBUG
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SECURE_HSTS_SECONDS = 31536000 if not DEBUG else 0
LOGGING = {'version':1,'disable_existing_loggers':False,'handlers':{'console':{'class':'logging.StreamHandler'}},'loggers':{'biblioteca':{'handlers':['console'],'level':'INFO','propagate':False}}}
