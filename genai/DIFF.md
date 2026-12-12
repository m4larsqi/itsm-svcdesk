---
lab3_genai_diff:
  instrumentation: "opentelemetry-instrumentation-genai-openai 1.2b0"
  spec_ref: "semantic-conventions-genai@e57c543b4889619eb2a05702471937db5119165d"
  attributes:
    - {name: gen_ai.operation.name, emitted: true, in_spec: true, stability: development}
    - {name: gen_ai.provider.name, emitted: true, in_spec: true, stability: development}
    - {name: gen_ai.request.max_tokens, emitted: true, in_spec: true, stability: development}
    - {name: gen_ai.request.model, emitted: true, in_spec: true, stability: development}
    - {name: gen_ai.request.temperature, emitted: true, in_spec: true, stability: development}
    - {name: gen_ai.response.finish_reasons, emitted: true, in_spec: true, stability: development}
    - {name: gen_ai.response.id, emitted: true, in_spec: true, stability: development}
    - {name: gen_ai.response.model, emitted: true, in_spec: true, stability: development}
    - {name: gen_ai.usage.input_tokens, emitted: true, in_spec: true, stability: development}
    - {name: gen_ai.usage.output_tokens, emitted: true, in_spec: true, stability: development}
    - {name: gen_ai.input.messages, emitted: false, in_spec: true, stability: development}
    - {name: gen_ai.output.messages, emitted: false, in_spec: true, stability: development}
---
<!-- ai-generated: 100% - Codex compared the captured span with the pinned OpenTelemetry registry -->

# GenAI attribute comparison

The OpenAI Python client 3.19.2 called the Ollama OpenAI-compatible chat-completions endpoint once with the local `smollm2:135m` model. OpenTelemetry Python SDK 1.45.0 captured the span through the instrumentor's normal hooks. [The SDK span export](spans.json) was written from the finished span without adding attributes by hand.

All ten emitted `gen_ai.*` attributes are present at development stability in the pinned registry. The span identifies the chat operation, the requested and returned model, request settings, response ID and finish reasons. Ollama returned 37 input tokens and 9 output tokens via the compatibility endpoint, and the instrumentor exported both counts.

The provider key has the value `openai` because the call uses the OpenAI client and protocol. The inference itself ran in Ollama. A dashboard that uses the provider key to infer the hosting service would therefore misclassify this request. The input and output message attributes are defined by the registry and absent from the capture. The default content settings keep the prompt and answer out of the span, while the metadata still supports latency and token-usage analysis.

[OpenTelemetry GenAI attribute registry at the pinned revision](https://github.com/open-telemetry/semantic-conventions-genai/blob/e57c543b4889619eb2a05702471937db5119165d/model/gen-ai/registry.yaml)
