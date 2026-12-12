<!-- ai-generated: 100% - Codex documented the measured Toxiproxy experiment -->

# Client and server latency

Toxiproxy added 150 ms of downstream delay with zero jitter. After a five-second warm-up, the client scheduled requests for 30 seconds at 40 requests per second over 64 connections. The client p99 was 246.050 ms. Interpolating the changes in the svcdesk histogram buckets over the same run gave a server p99 of 94.444 ms. The difference between the two reported percentiles was 151.606 ms.

The server timer starts when svcdesk receives a request and records the result when the response starts to leave the application. It includes the call to kb-index and excludes time spent in the downstream proxy. The client timer starts at the scheduled send time and includes response delivery through the proxy. The small excess over the configured delay can reflect network and scheduling overhead and the histogram's interpolation. The difference of aggregate p99s is a diagnostic comparison rather than an estimate of every request's network latency.
