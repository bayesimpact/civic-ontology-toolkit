import subprocess
import sys
import unittest


class FormerName(unittest.TestCase):
    def test_existing_imports_still_work(self):
        code = ("from bayes_ontology.monitor import monitor; from bayes_ontology import prepare, audit; "
                "import civic_ontology, civic_ontology.monitor as m; "
                "assert monitor is m.monitor and prepare is civic_ontology.prepare and audit is civic_ontology.audit")
        subprocess.run([sys.executable, "-B", "-c", code], check=True)


if __name__ == "__main__":
    unittest.main()
