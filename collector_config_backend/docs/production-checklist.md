# Production Checklist

Before production deployment:

- Use PostgreSQL, not SQLite.
- Set a strong `DJANGO_SECRET_KEY` and collector token salt.
- Put the service behind HTTPS/TLS.
- Store collector client secrets in a secret manager or protected environment.
- Set strict `DJANGO_ALLOWED_HOSTS`.
- Run migrations before application startup.
- Back up PostgreSQL and test restore procedures.
- Add rate limiting at the reverse proxy/API gateway for the token endpoint.
- Restrict admin access to trusted management networks/VPN.
- Monitor collector authentication failures, heartbeat age, ingestion failures, and configuration revision drift.
- For high telemetry volume, replace per-measurement persistence with bulk insert/COPY and migrate history to TimescaleDB.
- Add retention/compression/continuous aggregates in the telemetry platform if this backend becomes the long-term telemetry store.
- Load test the telemetry ingestion API with the actual expected measurement rate before production.
