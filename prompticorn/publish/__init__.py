"""Authoring and publishing artifacts (PRO-126).

``init`` scaffolds an artifact, ``validate`` checks it, ``publish`` writes it to
a git or local-directory source, and :mod:`prompticorn.api` lets a build script
generate one.

**Two trust levels, deliberately different.** A *declarative* artifact is inert
data: nothing in it executes, and what a consumer receives is verified against
its digest. An *entry-point provider* (group ``prompticorn.artifact_providers``)
is Python that runs when imported, so installing one carries the same trust as
installing any other dependency. See docs/reference/ARTIFACT_PUBLISHING.reference.md.
"""
