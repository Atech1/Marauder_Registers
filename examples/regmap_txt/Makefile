SUBDIRS := $(wildcard */.)

export PYTHONPATH := ../../.:$(PYTHONPATH)

all: generate

generate:
	python3 -m marauder_register -t txt
	python3 -m marauder_register

clean:
	@rm -rf csrconfig *.txt hw doc sw

.PHONY: all generate clean