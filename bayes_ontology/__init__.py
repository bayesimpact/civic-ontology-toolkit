"""The former name of civic_ontology. Kept so that existing imports go on working."""
import sys

import civic_ontology
from civic_ontology import *  # noqa: F401,F403
from civic_ontology import monitor

sys.modules[__name__ + ".monitor"] = monitor
