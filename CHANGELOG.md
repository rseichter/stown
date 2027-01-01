Change log
==========

"For those with an eye for the finer details, we salute you." _(Frankie Goes To
Hollywood)_

Release 1.4.0.dev2
------------------

2027-01-01: Pre-release

- Behaviour change: Symlinks which leave the target tree are now left alone,
  because they were probably created manually/deliberately. Previous stown
  releases could be forced to clobber these links.

- Added a bunch of tests to verify that stown behaves properly when users
  attempt to make it escape the directory tree.

Release 1.3.1
-------------

2026-12-20: Bugfix release

- Unlinking could fail without being registered by the unit test meant to
  catch this. Both the bug itself and the test have been fixed.

Release 1.3.0
-------------

2026-12-11: Feature release

- Creating of symlinks is now an idempotent operation. Already existing links
  are no longer unnecessarily deleted and created anew.

- Broken links are now replaced and a warning is reported, instead of causing
  stown to abort with an error message.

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
