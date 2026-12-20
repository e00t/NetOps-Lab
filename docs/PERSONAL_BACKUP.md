# Personal Backup and Restore

The API exposes a profile-scoped backup for the current browser cookie:

- `GET /api/v1/backup` returns a versioned JSON document.
- `POST /api/v1/backup/restore` validates and atomically replaces saved namespaces for the current profile.
- The backup does **not** contain the browser cookie, session token, or another profile's data.
- Restore is a replace operation, not a merge. Export a fresh backup before restoring.
- Maximum accepted backup size: 5 MiB. Unknown versions, unexpected keys, invalid namespaces, and non-object namespace values are rejected.
- The in-app export adds browser-local Skill Tree self-study marks and the selected language to the downloaded JSON. The raw API endpoint alone includes only SQLite profile namespaces.

These endpoints are intended for the local single-user installation. Keep backup files private. Anyone with access to a backup may be able to inspect training progress and reports.
