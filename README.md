# Agentic Mobile Automation Platform

Python-based agent orchestration + Mobilewright TypeScript bridge + BrowserStack real devices.

This MVP turns a requirement into a selection of reviewed scenarios, runs them, observes results, applies bounded recovery, and records quality evidence. It uses an optional OpenAI-compatible model for scenario selection. It does **not** permit generated executable code, arbitrary device commands, unrestricted exploration, or automatically modified assertions.

## Architecture

```mermaid
flowchart TD
  A[Requirement] --> B[Python planner: rules or LLM]
  B --> C[Policy gate: approved workflows]
  C --> D{Execution mode}
  D -->|Offline| E[Stateful simulator]
  D -->|Cloud| F[Mobilewright TypeScript bridge]
  F --> G[BrowserStack real device]
  G --> H[Step evidence]
  E --> H
  H --> I[Recovery and triage policy]
  I -->|One pre-action infrastructure retry| D
  I -->|Terminal| J[HTML JSON JUnit SQLite]
```

## Quick start: macOS / Linux

Python 3.10+ (3.12 recommended); Node 22.12+ for real devices. Offline mode does not require npm, an app, a model API key, or a BrowserStack subscription.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest -q
python -m agent --goal all
python -m agent --goal 'reject incorrect password'
```

The default execution mode is a **simulator**. Results explicitly identify that mode. Reports live under `runs/<run-id>/report.html`. On macOS, `open runs/<run-id>/report.html`.

## Included test scenarios

| ID | Requirement | Expected behavior |
|---|---|---|
| valid_login | Valid credentials | Welcome appears |
| invalid_login | Incorrect password | Invalid credentials appears |
| empty_login | Missing credentials | Required-field validation appears |
| add_to_cart | Login, open products, add headphones | Cart: 1 appears |

The included Android app is a local, intentionally simple demo with hard-coded **synthetic** credentials (`demo` / `demo123`), no backend or network. Do not use this authentication implementation in a real app. Each cloud scenario launches in a separate runner invocation. It assumes the app starts with its login page on every new session. Real applications with persisted login state may need an explicit reset fixture.

## Run the Android demo on BrowserStack

1. Build the APK with JDK 17, Gradle 8.9, Android SDK platform 35 and configured `ANDROID_HOME`.

   ```bash
   gradle -p demo-android assembleDebug
   ```

   Alternatively push the repository to GitHub and download `demo-apk` from the `Agent validation` workflow, after its Android job succeeds. APK output is `demo-android/app/build/outputs/apk/debug/app-debug.apk`.

2. Get your App Automate account credentials: https://www.browserstack.com/accounts/settings

3. Copy `.env.example` to `.env`, set credentials, then load it locally (`.env` is ignored by Git). Environment is not auto-loaded; use the following shell commands.

   ```bash
   cp .env.example .env
   # Edit .env and set BROWSERSTACK_USERNAME and BROWSERSTACK_ACCESS_KEY.
   set -a; source .env; set +a
   curl --fail-with-body -u "$BROWSERSTACK_USERNAME:$BROWSERSTACK_ACCESS_KEY" \
     -X POST https://api-cloud.browserstack.com/app-automate/upload \
     -F 'file=@demo-android/app/build/outputs/apk/debug/app-debug.apk'
   ```

   Set `BROWSERSTACK_APP` in `.env` to the returned `app_url` (starts with `bs://`). Source `.env` again. Never share access keys or commit your `.env`.

4. Install the Mobilewright dependencies and execute a real test (may incur cloud charges).

   ```bash
   npm install --prefix mobile
   npm run typecheck --prefix mobile
   python -m agent --mode cloud --allow-cloud --goal valid_login --platform android
   python -m agent --mode cloud --allow-cloud --goal all --platform android
   ```

5. Review the Python report and per-attempt `runner.log` for Mobilewright output and BrowserStack session links when available. Inspect device logs and videos at https://app-automate.browserstack.com/ .

`DEVICE_NAME` is a regex (default `Google Pixel 8` for Android or `iPhone 15` for iOS). Change it based on your available device inventory. One worker per invocation and one scenario at a time by design. Retry budget is one per scenario, only when a known pre-action allocation error is reported without step evidence. Runner timeout and ambiguous errors do not trigger replay.

### iOS

The cloud bridge has an iOS device profile. Supply your own compatible signed IPA uploaded to BrowserStack, set `APP_BUNDLE_ID` and `BROWSERSTACK_APP`, set `DEVICE_NAME` to an available iPhone, and choose `--platform ios`. Adjust the reviewed catalog to your actual accessibility identifiers and visible text. No iOS app binary or source is bundled and iOS execution is not verified.

### Integrate your own app

Change `scenarios/catalog.json` to reflect your approved workflows, accessibility selectors, expected assertions and synthetic test data. For additional action types update the Python policy, simulator, TypeScript bridge and tests together. Keep real credentials out of the catalog. The bridge rechecks plan steps against this file before execution. This MVP is catalog-driven rather than open-ended test generation.

## Optional LLM planning

```bash
export OPENAI_API_KEY='your-key'
export OPENAI_MODEL='your-supported-model-id'
# Optional: OPENAI_BASE_URL=https://your-compatible-host/v1
python -m agent --provider llm --goal 'Verify login with incorrect password and missing fields'
```

The model receives the requirement and descriptions of approved scenarios (not credentials, device screenshots, or logs). It returns JSON scenario IDs. Unknown/duplicate IDs, unsupported output and empty selections fail closed. The rules provider is an offline baseline, not an LLM. No model is auto-selected. Only send non-sensitive requirements to your configured model provider. Live LLM calls have not been verified; the API response validation is tested locally.

## Recovery and negative demonstrations

```bash
python -m agent --goal valid_login --fault infra
python -m agent --goal valid_login --fault locator
python -m agent --goal valid_login --fault assertion
```

- `infra`: first attempt reports allocation failure; agent observes it and retries once.
- `locator`: a synthetic primary-selector failure is recovered via a known alternate. Real bridge tries only pre-approved alternatives before a mutation. A fallback is not attempted after tap/fill failure.
- `assertion`: deliberate failing assertion, no retry, process exit 1. Assertions never use fallback selectors or get rewritten.

Failure classifications are heuristic categories (not proven root causes). An action failure can be a device issue or a bad locator; a failed assertion can result from environmental issues as well as app defects. Manual investigation remains necessary.

## Reports and history

- `report.html`: summary, pass rate, scenario outcomes and full agent decision evidence.
- `report.json`: machine-readable results, step events and retry decisions.
- `junit.xml`: integration with CI reporting.
- `history.sqlite`: immutable run records keyed by run ID (local persistence; CI artifacts are per run).
- `attempt-N/runner.log`: cloud runner output, known credentials redacted; still treat logs/artifacts as sensitive. Cloud provider evidence remains on BrowserStack. Restrict artifact access and retention.

Exit codes: 0 all passed, 1 at least one scenario failed/errored, 2 configuration or orchestration error. Never interpret simulation metrics as real-device measurements.

## GitHub Actions

`ci.yml` runs Python tests, TypeScript typecheck and builds the demo APK. `browserstack.yml` is manually dispatched to avoid unintended cloud usage. Create an environment named `browserstack` and add secrets `BROWSERSTACK_USERNAME`, `BROWSERSTACK_ACCESS_KEY`, `BROWSERSTACK_APP`. For iOS add `BROWSERSTACK_IOS_APP` and environment variable `IOS_BUNDLE_ID`. Configure required reviewers if desired. Reports are uploaded even if test execution fails.

## Validation / limitations

- 21 Python tests passed locally; four normal simulated scenarios passed; each of the three injected faults behaved as intended.
- No live BrowserStack sessions, native Android APK compilation, npm dependency installation/typecheck, or live LLM calls were performed in the authoring environment. npm registry DNS was unavailable. Dependencies are pinned to a documented sample-repository-compatible Mobilewright/driver combination; run npm install and commit the resulting lockfile after verifying it. New releases may require adapter changes.
- BrowserStack Mobilewright is documented as Beta. Cloud reliability, device availability and locator matching must be validated on your app.
- Bounded recovery is policy-driven; no visual autonomous exploration, automatic source changes, Jira writes, live dashboard service, or parallel device scheduling in this release.

## References

- https://mobilewright.dev/docs/cloud-providers/browserstack
- https://mobilewright.dev/docs/getting-started/writing-tests
- https://www.browserstack.com/docs/app-automate/mobilewright/get-started/run-your-first-test
- https://github.com/BrowserStackCE/MobileWright-Sample-Repo (dependency compatibility reference only; no credentials copied)
