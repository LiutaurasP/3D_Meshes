# smoke_test.py starts the whole app and is run on its own (python tests/smoke_test.py),
# so pytest must not import it while collecting the other tests.
collect_ignore = ["smoke_test.py"]

import os  # noqa: E402

os.environ["SUBDRON_DATA"] = ""  # tests never use a real data folder that was set on this computer
