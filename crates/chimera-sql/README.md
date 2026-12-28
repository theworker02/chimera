# chimera-sql

[![chimera-sql](https://img.shields.io/crates/v/chimera-sql?style=flat-square&label=chimera-sql)](https://crates.io/crates/chimera-sql)
[![Workspace checks](https://img.shields.io/github/actions/workflow/status/theworker02/chimera/ci.yml?branch=main&style=flat-square&label=workspace%20CI)](https://github.com/theworker02/chimera/actions/workflows/ci.yml)

Minimal SQL engine over `chimera-consensus-dag` `KvStore` key prefixes.

Supported statements:

- `CREATE TABLE name (col TYPE, ...)`
- `INSERT INTO name VALUES (...)`
- `SELECT * FROM name [WHERE col = val] [LIMIT n]`
- `UPDATE name SET col = val [WHERE col = val]`
- `DELETE FROM name [WHERE col = val]`

Pure Rust — no external SQL parser dependencies.
