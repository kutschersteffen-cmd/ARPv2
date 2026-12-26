## 12. Where to start for a typical change

| You want to | Start here | Then |
| --- | --- | --- |
| Add a route | The router in `backend/arp/api/routers` that owns the path (section 8) | Put the logic in the domain, not in the router. Export the API contract with `backend/scripts/export_openapi.py`, then run `npm run gen:api` in `frontend` |
| Add a screen | `frontend/src/App.tsx` for the address, the `index.ts` of the domain under `frontend/src/features` | Read data with `frontend/src/api/typedClient.ts` and TanStack Query |
| Use data of another domain | `backend/arp/domains/<other>/public.py` (section 5) | If the name is missing there, add it to `public.py`; never import the inside of the other domain |
| Let a shared package call a domain | `backend/arp/platform/hooks.py` | Fill the slot in `backend/arp/runtime/container.py` |
| Add long-running work | `backend/arp/runtime/job_kinds.py` and `backend/arp/runtime/job_handlers.py` (section 9) | Add the job with `enqueue` from `backend/arp/job_runtime/jobs.py`; say what happens when the worker is lost |
| Add or change a table | The ORM module that holds its neighbours (section 10) | One new revision in `backend/migrations/versions`, safe to run twice, exactly one head |
| Add a field to an extraction | A schema in `backend/arp/presets`, or the Schema Workbench in the app | Checks on the value are in `backend/arp/checks`, units in `backend/arp/normalise` |
| Change how a value is found or verified | `backend/arp/extraction/pipeline.py`, `backend/arp/retrieval` | Run the golden set, because results can change without a failing test |
| Change who may do something | `backend/arp/api/auth.py`, `backend/arp/core/auth.py` | Test with every role |
| Add a setting | `backend/arp/config.py` | Give it a safe default; secrets only in the environment file |
| Give the agent a new read | `backend/arp/platform/semantic` for the port, the domain's `semantic` module for the data | Register it in `wire()` |

Before you start, look the package up in section 4 to see who uses it. A package with many users needs the whole test suite.

## 13. How to read and renew this file

- **Imports** are exact: every `import` in the code is counted, also the ones inside functions.
- **Routes** are exact: the list is compared with the API contract, and the script stops when one is missing.
- **Flows and tables** follow the calls in the code. A call on an object is matched by the name of the method, so a table can be listed that one request does not touch. Calls through hooks and database triggers are not followed.
- **Descriptions** of packages and flows are written by hand. The script stops when a package has no description or when a screen, route or handler of a flow is gone.
