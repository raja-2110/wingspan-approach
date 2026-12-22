# Wingspan Approach

Run the account logbook locally with Python 3.12 from this folder.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest
LOCAL_HTTP=1 python server.py
```

Open http://127.0.0.1:5050/account.html. Use sample entries. Static hosting alone supports the browser logbook, practice and study pages. The dashboard totals cover browser data only. The account logbook uses separate server storage. No automatic import from Firebase or browser storage occurs.

The study assistant ranks matching terms by inverse document frequency across question bank entries. It displays existing explanations. The materials have not been independently validated.

## Before public use

Use HTTPS, unset LOCAL_HTTP, configure SESSION_SECRET with a random secret from a secret manager and set WING_DB to a private persistent SQLite path outside the web root. Default storage is wing-private.sqlite3 in the parent directory. A random signing key is generated at startup when SESSION_SECRET is absent. Restarts then invalidate sessions.

The development server is for local testing. Before production, deploy via a WSGI server, configure shared rate limiting and trusted proxy handling, review recovery and revocation behavior, review third-party scripts on the same origin, and test backups and retention. The existing Firestore deployment requires a separate access review.

## Account recovery

Sign in and open Set up password recovery. Confirm your password to create a one-time recovery code. Keep the code offline. Replacing a code cancels the old one. Use Forgot your password with the username, code and new password. The reset invalidates all account sessions. Sign in again to generate another code. There is no email reset. Without a saved code and without the password, self-service recovery is unavailable.

## Study features

The dashboard totals subject results for recent attempts in this browser only. Older attempts without topic breakdowns are excluded. Browser data is shared by anyone using that profile.

AI explanations are optional and disabled by default. To enable, set OPENAI_API_KEY on the server and optionally TUTOR_MODEL (default gpt-4.1-mini). This sends the selected question bank entry to OpenAI on a signed-in user's explicit click. Requests may incur charges. Configure provider budgets and restrict registration before enabling a public endpoint. Never put a provider key into the static pages. Run node build-bank.cjs after editing questions-bank.js and deploy both files together. The server expects the generated study-bank.json beside server.py. The test suite simulates the provider without making live requests.

## Practice assets

The practice page serves its own stylesheet and PDF library. Run `npm ci --ignore-scripts` and `sh build-assets.sh` after changing practice markup, styles or library versions. Commit the regenerated files. The browser test exercises mock-test submission and checks the downloaded PDF signature.
