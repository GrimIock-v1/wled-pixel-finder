FROM python:3.12-alpine

LABEL org.opencontainers.image.source="https://github.com/GrimIock-v1/wled-pixel-finder" \
      org.opencontainers.image.description="Mobile-friendly WLED pixel identification and segment builder"

WORKDIR /app
COPY app/ /app/
RUN addgroup -S app && adduser -S -G app app && chown -R app:app /app
USER app
EXPOSE 8765
ENV PORT=8765 PYTHONUNBUFFERED=1
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD wget -qO- http://127.0.0.1:8765/healthz >/dev/null || exit 1
CMD ["python", "/app/server.py"]
