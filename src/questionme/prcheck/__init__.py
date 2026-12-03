"""Stateless pull-request check (workstream W11, roadmap step 5).

A GitHub Action reviews a pull request from its diff and the private repo's pack knowledge
only. It never reads the user's answers or local memory, takes its model key from a GitHub
secret, and comments only on private repositories unless the user allows otherwise. The
questions it posts carry a small machine-readable payload so ``questionme pr-check import``
can bring them into local memory, where taps and history stay in one place.

Modules:

* ``diff`` parses a unified diff and serves it through a read-only connector.
* ``config`` reads the check's settings file (it lives in the private repo).
* ``run`` runs one stateless review in a throwaway data folder.
* ``payload`` and ``comment`` turn the result into a short PR comment.
* ``github_api`` is the Action's GitHub client: it reads the pull request and writes only
  its own comment. It is not a connector and the review loop never sees it.
* ``action`` is the Action's entry point; ``importer`` brings comments into local memory.
"""
