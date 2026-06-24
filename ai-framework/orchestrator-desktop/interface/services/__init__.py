"""Per-domain service mixins for the OrchestratorInterface facade.

Each mixin groups a cohesive set of interface methods (e.g. diagnostics,
git/github, workflow). OrchestratorInterface inherits from all mixins, so the
methods still operate on the same `self` (shared state and helpers like
self._ok / self._err / self._active_project). This physically splits the large
api.py file by domain WITHOUT changing any behavior or the public contract.
"""
