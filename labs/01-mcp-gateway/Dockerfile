FROM golang:1.27-bookworm AS build
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download
COPY . .
ARG BUILD_TAGS=""
RUN CGO_ENABLED=0 go build -trimpath -ldflags="-s -w" -tags "$BUILD_TAGS" -o /out/lab ./cmd/lab \
 && CGO_ENABLED=0 go build -trimpath -ldflags="-s -w" -tags "$BUILD_TAGS" -o /out/verify-audit ./cmd/verify-audit

FROM debian:bookworm-slim
COPY --from=build /etc/ssl/certs/ca-certificates.crt /etc/ssl/certs/
COPY --from=build /out/ /opt/lab/
# SPIRE attests each executable path. Hard links share the same binary contents.
RUN cd /opt/lab && for role in gateway mock operator agent-a agent-b analyst-a analyst-b; do ln lab "$role"; done
ENV BIN_DIR=/opt/lab \
    KEY_DIR=/keys \
    DATA_DIR=/data \
    SPIFFE_ENDPOINT_SOCKET=unix:///run/spire/agent/public/api.sock
ENTRYPOINT []
CMD ["/opt/lab/gateway", "gateway"]
