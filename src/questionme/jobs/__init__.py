"""Background jobs: reviews run in the background so a tool call returns at once.

Claude apps can cut off an MCP tool call that runs past about a minute, so ``review_target``
only queues a review and returns its id; :class:`~questionme.jobs.runner.JobRunner` runs it
on a background thread, and questions arrive through ``list_questions``.
"""

from questionme.jobs.runner import JobRunner, recover_interrupted

__all__ = ["JobRunner", "recover_interrupted"]
