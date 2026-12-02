SUBDIRS := $(wildcard */.)

export PYTHONPATH := ../../.:$(PYTHONPATH)

all: generate

generate:
	python3 -m marauder -t txt
	python3 -m marauder

clean:
	@rm -rf csrconfig *.txt hw doc sw

.PHONY: all generate clean