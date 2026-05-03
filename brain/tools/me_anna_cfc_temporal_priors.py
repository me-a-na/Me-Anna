#!/usr/bin/env python3
"""Compatibility wrapper for the renamed P21 Temporal Prior Compiler.

Canonical code lives in ``me_anna_temporal_prior_compiler``. This module exists
only so old persisted scripts/imports do not break after the CFC naming cleanup.
It is not a neural CfC model.
"""

from __future__ import annotations

from me_anna_temporal_prior_compiler import *  # noqa: F401,F403
