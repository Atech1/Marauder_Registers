SUBDIRS := $(wildcard */.)

export PYTHONPATH := ../../.:$(PYTHONPATH)

all: generate build

generate:
	python3 -m marauder_register -t yaml

build:
	python3 -m marauder_register

clean:
	@rm -rf csrconfig *.yaml hw doc sw

.PHONY: all generate clean