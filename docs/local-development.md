# Local development
From a complete test copy use Node 24, Python 3.10 or a verified 3.12 environment, Chrome and separate terminals. Supply variables in the process environment. A template is not automatically loaded.
~~~powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r services/requirements.lock pytest==8.4.2
$env:DEMO_MODE='true'
$env:APP_ENV='local'
python -m uvicorn main:app --app-dir services --host 127.0.0.1 --port 8000 --no-access-log
~~~
~~~powershell
Set-Location apps/web
npm.cmd ci
npm.cmd run lint
npm.cmd run build
npm.cmd start
~~~
Open http://127.0.0.1:3000. For offline evaluator development use DEMO_MODE=false on loopback only in a separate backend with the validation overlay. Never expose the shared developer workspace. Check /health/ready on port 8000 before starting the browser tests.
