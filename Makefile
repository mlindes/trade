IMAGE_NAME := trade
IMAGE_TAG  := 0.0.1

.PHONY: build-trade-container
build-trade-container:
	docker build -t $(IMAGE_NAME):$(IMAGE_TAG) .
