# Capstone 3 Evidence

- `10-persisted-state-after-restart.png` - data after restart
- `11-sqlite-persistence-git-commit.png` - SQLite persistence commit

Swagger walkthrough re-run from the Hands-on 3 commit `f06d4cd` with a fresh SQLite file:

- `67-ho3-pytest-and-crud-demo.*` - 26 passed; `examples.sqlite_crud_demo` shows Create/Read/Update/Delete
- `68-ho3-docs-endpoints.png` - /docs with the original endpoints
- `69-ho3-two-devices-summary.png` - Branch Router and Floor Switch persisted; summary 2 / 2 / 0, types router and switch
- `70-ho3-one-offline-alert.png` - one alert after PATCHing the router offline twice
- `71-ho3-devices-after-restart.png` - both devices still present after restarting Uvicorn