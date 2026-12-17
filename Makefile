.PHONY: test native cuda tools check clean
ARCH ?= sm_120
CFLAGS ?= -O2 -std=c11 -Wall -Wextra
CXXFLAGS ?= -O2 -std=c++17 -Wall -Wextra
build:
	mkdir -p build
build/locate.o: native/locate.c native/locate.h | build
	$(CC) $(CFLAGS) -c $< -o $@
native: build/locate.o
	$(CXX) $(CXXFLAGS) native/audit.cpp $< -o build/audit
	$(CC) $(CFLAGS) native/test.c $< -o build/test-locate
	./build/test-locate
	printf 'abc [A]' | ./build/audit '[A]' | grep '"offset":4'
cuda: build/locate.o
	nvcc -std=c++17 -arch=$(ARCH) native/locate.cu $< $(LDFLAGS) -o build/audit-cuda
tools: | build
	cd tools/shard && go test ./... && go build -o ../../build/shard .
	rustc --edition=2021 --test tools/footprint/main.rs -o build/test-footprint
	./build/test-footprint
	rustc --edition=2021 -O tools/footprint/main.rs -o build/footprint
test:
	python3 -m unittest discover -s tests -v
	node --test tests/metrics.test.js
check: test native tools
clean:
	rm -rf build

.PHONY: rmsnorm
rmsnorm: | build
	nvcc -std=c++17 -O3 -arch=$(ARCH) native/rmsnorm.cu $(LDFLAGS) -o build/rmsnorm
