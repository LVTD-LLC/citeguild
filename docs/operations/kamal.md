# Production releases

Push reviewed changes to main. CI runs five checks. It then calls the deploy
workflow with a short-lived GHCR token, Tailscale OAuth credentials and a
dedicated SSH key. Set the repository variables `PROD_SSH_KNOWN_HOSTS` and
`PRODUCTION_HEALTHCHECK_URL` to the verified host key and the public
`https://citeguild.com/api/healthcheck` URL. Keep application secrets on
the host. Never commit environment files.

Kamal starts the web server first. Six consecutive checks must confirm the
commit, attempt ID, PostgreSQL, Redis and Qdrant. Kamal then starts the worker
from the same image. Six more checks must also confirm worker readiness.
To retry the current main revision, run the CI workflow manually.
If web checks fail, inspect the web logs before replacing the worker.
For rollback, check database compatibility, revert the release on main
and verify the new CI run. Do not start a second scheduler on a former host.

## Host preparation and recovery

Keep `deployment/services.yml` in the deploy user's `citeguild-ops` directory.
This separate Compose project uses the external `citeguild-private` network.
Only the reporting relay also joins the proxy network. Restore the protected
environment files in `env/`, the reporting configuration in `relay/` and
the local Redis, MJML and relay images from the backup. Create the
`citeguild-media` volume and `control/` directory. Set `DATA_SET` in the
Compose project .env to the restored volume suffix. PostgreSQL 18 stores data
under /var/lib/postgresql. Mount that parent directory.

Restore the reporting role before the PostgreSQL dump. Load the Redis snapshot
into a new volume with append-only logging disabled, then enable it and verify
the rewrite before restart. Restore the Qdrant snapshot into an empty collection
and check the exact point count. Restore media with its original ownership.
Compare table counts with the source. Never replace a live volume during a test.

For an isolated web test, create `control/maintenance` and set the repository
variable `CITEGUILD_WEB_ONLY=true`. The new server returns 503 except for
health checks. This flag skips worker deployment and checks the origin
directly. Stop all previous writers before the last export. Remove the flag
and the maintenance file during cutover. Check the public URL, legacy
integrations and worker status. After accepting writes on a new database,
reconcile those writes before any return to the previous server.
