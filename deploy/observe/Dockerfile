FROM alpine:3.20 AS python-runtime
RUN apk add --no-cache 'python3~3.12'

FROM python-runtime AS build
WORKDIR /src
COPY collector.py ./
RUN python3 -c "import py_compile; py_compile.compile('collector.py', cfile='collector.pyc', doraise=True)"

FROM python-runtime
ARG APP_VERSION
LABEL org.opencontainers.image.revision="${APP_VERSION}"
WORKDIR /app
COPY --from=build /src/collector.pyc ./
COPY index.html dashboard.js dashboard.css ./
RUN adduser -D -u 10003 observer && mkdir -p /data && chown observer:observer /data
USER observer
CMD ["python3", "collector.pyc"]
