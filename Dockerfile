FROM python:3.12-slim
WORKDIR /lab
COPY contextlab ./contextlab
COPY plans ./plans
COPY examples ./examples
USER 65534:65534
ENTRYPOINT ["python", "-m", "contextlab"]
CMD ["plan", "--pilot"]
