# Changelog

## 0.3.6

### Added
- `create_package` takes `record_changes`. By default changes are recorded for every software component but `LOCAL`, as before; pass `False` for a local component of another name (e.g. `ZLOCAL`, local ABAP for Cloud Development), which refuses change recording.

### Fixed
- A login that SAP refuses with 401 while the session still sends the cookies of an expired session is repeated once without them. SAP checks an expired logon ticket (`MYSAPSSO2`) before the basic credentials and refused the login although user and password were right. A login that sent no cookies is not repeated, so a wrong password still counts as one failed logon.

## 0.3.5

### Added
- ABAP language version: `get_language_version` (the object's version and the versions it may have), `set_language_version` (changes and activates it; activation errors such as APIs not released for cloud development are raised as `ActivationError`, the active version stays), and a `language_version` argument on `create` (`standard`, `cloudDevelopment`, `keyUser`; also `X`, `5`, `2`). Works for classes, interfaces, function groups, tables, structures, CDS views, service definitions, access controls, metadata extensions, data elements, domains, lock objects, job catalog entries and templates, and more. Reports are refused by SAP ("ABAP language version 5 is not allowed in this software component") and deleted again by `create`.
- Release state of APIs: `get_api_release_state` returns the contracts (C0 to C4) with their states, whether the object can be used in ABAP for Cloud Development and by key users, and the successors SAP names, e.g. `I_CURRENCY` for table `TCURX`.
- ATC check variants (object kind CHKV): `get_check_variant`, `save_check_variant` (create or overwrite with checks and parameter overrides, activate), `delete_check_variant`, `list_atc_checks` and `get_atc_check` (a check's parameters with their descriptions and defaults). Unknown checks and parameters are refused before saving: SAP accepts an unknown check and dumps on activation.
- Lock objects: `create_lock_object` (primary and secondary tables, lock modes, lock parameters; activation generates `ENQUEUE_`/`DEQUEUE_<name>`), `get_lock_object`.
- Application jobs: `create_job_catalog_entry`, `get_job_catalog_entry`, `create_job_template`, `get_job_template`.
- Application log objects: `create_application_log_object`, `get_application_log_object`.

### Fixed
- A session that SAP dropped after being idle for too long (`400 Session Timed Out or Not Found`) logs in again and repeats the request once, like a 401 or a rejected CSRF token. Until now every client that sat idle longer than the session timeout failed its next request.

## 0.3.4

### Fixed
- A failed `lock` (e.g. a 404 for an object that does not exist) no longer leaves the client stateful. Until the next successful unlock every request went out stateful, and SAP then paired the short descriptions of `node_contents`/`package_contents` with the wrong objects. A failed `unlock` also leaves the client stateless.

## 0.3.3

### Fixed
- An expired session is also noticed on reads: a 401 logs in again and repeats the request once, like the 403 of a write.
- `search_object` raises an error for a failed response instead of parsing the error page as XML.
- `run_class` raises `ClassRunError` for a class that does not exist, is not active or does not implement `IF_OO_ADT_CLASSRUN`. SAP answers these with a normal output.

## 0.3.2

### Fixed
- `activate` and `activate_objects` raise `ActivationError` for objects that don't exist. SAP reports a successful activation for them, e.g. for authorization fields and objects without any message, for classes and programs with only an error message.

## 0.3.1

### Added
- Authorization fields: `create_authorization_field`, `get_authorization_field`, `update_authorization_field`. Failed saves report SAP's check messages (e.g. a missing check table) instead of a generic error.

## 0.3.0

### Changes that can affect existing code
- `activate` raises `ActivationError` when the object is still inactive afterwards. SAP reports a successful activation for tables and CDS views that fail to activate (e.g. a field named like a reserved word), which `activate` used to return as success.
- `create_domain` and `create_table_type` activate the new object (`activate=False` to skip). Table types used to stay inactive.

### Added
- Mass activation and deletion: `activate_objects`, `delete_objects`, and `inactive_objects`
- Domains: fixed values (single values and intervals), output length, conversion exit, sign, lowercase and value table in `create_domain`; `get_domain`, `update_domain`
- Data elements: `create_data_element` (typed by a domain, a built-in type or as a reference, with field labels, search help and parameter ID), `get_data_element`, `update_data_element`
- Message classes: `create_message_class`, `get_message_class`, `get_messages`, `set_messages`, `delete_messages`
- Authorization objects: `create_authorization_object`, `get_authorization_object`, `update_authorization_object`
- BAdIs: `create_enhancement_spot` and `get_enhancement_spot` for BAdI definitions; `create_enhancement_implementation`, `get_enhancement_implementation`, `update_enhancement_implementation` for BAdI implementations with filter conditions
- OData service bindings: `publish_service_binding` (returns the service URLs), `unpublish_service_binding`, `get_service_binding`
- Number range objects: `create_number_range_object`

## 0.2.0

### Changes that can affect existing code
- Errors are raised as `AdtError` subclasses (`NotFoundError`, `ObjectLockedError`, `ActivationError`, ...) with shorter messages containing SAP's error text. They are still `Exception`s, but code matching the old message texts needs updating. The full SAP response is available as `error.response_text`.
- `run_unit_test` returns each alert's `stack` as a list of dicts instead of an XML element, and adds `test_class` and `test_method`.

### Added
- Repository browsing: `package_contents`, `node_contents`, `object_package_path`
- Packages: `create_package`
- Transports: `transport_info`, `create_transport`, `list_transports`, `release_transport`, `delete_transport`, and a `transport` argument on `create`, `set_object_source` and `delete`
- SQL data preview: `run_query`
- Running classes with console output: `run_class`
- ATC: `run_atc`, `list_check_variants`, `default_check_variant`, `atc_documentation`
- Code navigation: `find_definition`, `where_used`, `code_completion`
- Runtime errors (short dumps): `list_dumps`, `get_dump`
- More object types: structures, service definitions and behavior definitions in `create`; `create_domain`, `create_table_type`, `create_service_binding`
- Expired sessions are reconnected automatically while no object is locked (`AdtClient(reconnect=False)` to disable)

### Fixed
- `client` and `language` passed to `AdtClient` are sent to SAP; before, the system's default client was used
- Special characters such as `&` or `"` in descriptions no longer produce invalid requests
- Locking packages failed with 406
- `syntax_check` failed on messages with a start and end position, and dropped messages in column 0
- `prettyprint_settings` failed with 415
- `activate` crashed on HTTP errors instead of raising them
- Calling `login` a second time failed
- Python 3.7 and 3.8 failed to import the package
- Installing from source on Python 3.7 failed

### Other
- Unit and integration tests, and CI on Python 3.7 to 3.13
- Automated PyPI releases from GitHub releases
