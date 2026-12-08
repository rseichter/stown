Change log
==========

"For those with an eye for the finer details, we salute you." _(Frankie Goes To
Hollywood)_

Release 1.2.2.dev1
------------------

2026-12-08: Bugfix pre-release

- Fix: Make the creation of symlinks an idempotent operation. Existing links
  are no longer deleted and created anew, thus avoiding issues related to file
  system modification times.

Release 1.2.1
-------------

2026-02-15: Maintenance release

- Add licensing information to the Python project definition, to be used during
  the build process.

- No changes to functionality.

Release 1.2.0
-------------

2025-02-26: Feature release

- Introduce the ability to ignore sources with names matching a user-defined
  regular expression.

Release 1.1.0
-------------

2025-02-25: Feature release

- Introduce the ability to override existing target symlinks with names
  matching a user-defined regular expression.

- Switch to custom logic for the detection of identical files.

Release 1.0.0
-------------

2025-02-23: Initial stable release
