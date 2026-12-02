SUBDIRS := $(wildcard */.)

export PYTHONPATH := ../../.:$(PYTHONPATH)

all: generate

generate:
	python3 -m marauder -t json
	python3 -m marauder

clean:
	@rm -rf csrconfig *.json hw doc sw

.PHONY: all generate clean