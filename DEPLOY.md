# Container release

Build with `docker build -t candidate .`. Serve container port 8080 behind an HTTPS reverse proxy. The release workflow builds on pushes and pull requests and checks the running image in Chromium. To test locally with the service on port 8080, install Python Playwright and Chromium and run `python browser_check.py`.

Only a manual workflow run on main publishes the tested image to GitHub Container Registry. Configure production environment reviewers and package permissions before enabling releases. An optional production secret DEPLOY_HOOK must be an HTTPS endpoint accepting an image form field containing the commit-tagged image reference. The host needs registry access. Without that secret the workflow stops at publication. Check the running revision and logs after rollout. Roll back using the prior image tag.

## Storage and credentials

Mount a permanent volume at /data writable by UID 10001. Keep a single instance with one Gunicorn worker and use a stable random SESSION_SECRET of at least 32 characters. Keep LOCAL_HTTP unset. Serve the application at the origin root. Configure rate limits at the reverse proxy. See README.md for the optional AI service and privacy limitations.

Run backup.py on a trusted machine with access to the mounted volume. Set WING_DB to the absolute path of logbook.sqlite3 and pass a new backup filename as the only argument. Schedule encrypted off-host copies and test restores. For recovery stop the service, restore the snapshot into a fresh volume, set ownership and rotate SESSION_SECRET before starting. Do not combine a restored file with old WAL files.
