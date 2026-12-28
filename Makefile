# One entry point for the whole study. Needs OMNeT++, INET and Simu5G on the PATH.
#
#   make smoke       2-second baseline run, to check the installation
#   make simulate    every experiment, all replications (JOBS=n to limit parallel runs)
#   make analyze     KPIs, summary tables and figures from the raw results
#   make all         simulate, then analyze
#   make qtenv       watch the baseline in the graphical runtime
#   make test lint   unit tests and style checks of the analysis code

PYTHON ?= python3
NED_PATH = .:$(SIMU5G_ROOT)/simulations

.PHONY: all smoke qtenv simulate analyze figures test lint clean

all: simulate analyze

smoke:
	cd simulation && simu5g -u Cmdenv -n $(NED_PATH) -c Smoke -r 0 \
		--result-dir=/tmp/ceng645-smoke --cmdenv-redirect-output=false > /dev/null && echo "smoke run OK"

qtenv:
	./simulation/qtenv.sh

simulate:
	./simulation/run.sh

analyze:
	cd analysis && $(PYTHON) -m ceng645 all

figures:
	cd analysis && $(PYTHON) -m ceng645 figures

test:
	cd analysis && $(PYTHON) -m pytest -q

lint:
	cd analysis && $(PYTHON) -m ruff check .

clean:
	rm -rf simulation/results build
