from __future__ import annotations

import json
from collections.abc import Sequence

import requests
from llama_index.core.base.llms.types import ChatMessage
from llama_index.core.base.llms.types import ChatResponse
from llama_index.core.base.llms.types import CompletionResponse
from llama_index.core.base.llms.types import CompletionResponseGen
from llama_index.core.base.llms.types import MessageRole
from llama_index.core.bridge.pydantic import Field
from llama_index.core.llms.callbacks import llm_completion_callback
from llama_index.llms.ollama import Ollama


class CustomOllama(Ollama):
    """Custom Ollama wrapper that uses the generate API rather than chat.

    This class is intended for models that work correctly with Ollama's
    generate endpoints but are incompatible with the chat API expected by
    LlamaIndex. It exposes the same LlamaIndex-friendly methods but routes
    completion and streaming calls to ``/api/generate``.
    """

    use_generate_api: bool = Field(
        default=True,
        description='Use the generate API rather than the chat API',
    )

    @llm_completion_callback()
    def complete(
        self,
        prompt: str,
        formatted: bool = False,
    ) -> CompletionResponse:
        """Synchronous completion using Ollama's generate API.

        If ``use_generate_api`` is False the method falls back to the
        parent class's chat-based completion.

        Args:
            prompt: The prompt text to send to the model.
            formatted: Indicator whether the prompt is pre-formatted.

        Returns:
            A :class:`CompletionResponse` containing the generated text
            and the raw API response.
        """
        if not self.use_generate_api:
            # Delegate to the parent class' complete implementation.
            return super().complete(prompt, formatted=formatted)

        # Build request options by merging instance model kwargs with
        # any overrides provided by the caller.
        request_kwargs: dict[str, object] = {}
        # _model_kwargs is provided by the base Ollama class; keep its
        # contents but allow caller kwargs to override.
        request_kwargs.update(
            getattr(self, '_model_kwargs', {}) or {},
        )

        # Construct payload for the generate endpoint.
        payload: dict[str, object] = {
            'model': self.model,
            'prompt': prompt,
            'stream': False,
            'options': {
                'temperature': request_kwargs.get('temperature', 0.2),
                'num_predict': request_kwargs.get('num_predict', 768),
                'repeat_penalty': request_kwargs.get('repeat_penalty', 1.05),
                'top_p': request_kwargs.get('top_p', 0.9),
                'top_k': request_kwargs.get('top_k', 40),
                # Pass-through options that may be provided by callers.
                'num_ctx': request_kwargs.get('num_ctx'),
                'num_batch': request_kwargs.get('num_batch'),
            },
        }

        url = f"{self.base_url}/api/generate"

        resp = requests.post(
            url,
            json=payload,
            timeout=self.request_timeout,
        )
        resp.raise_for_status()

        data = resp.json()  # type: dict[str, object]
        text = str(data.get('response', '') or '')

        return CompletionResponse(text=text, raw=data)

    @llm_completion_callback()
    def stream_complete(
        self,
        prompt: str,
        formatted: bool = False,
    ) -> CompletionResponseGen:
        """Streamed completion via the Ollama generate API.

        When ``use_generate_api`` is False this falls back to the parent
        implementation. Otherwise it opens a streaming request to the
        generate endpoint and yields ``CompletionResponse`` objects as
        chunks arrive.

        Args:
            prompt: The prompt text to stream to the model.
            formatted: Indicator whether the prompt is pre-formatted.

        Returns:
            A generator that yields incremental :class:`CompletionResponse`
            objects as the stream produces output.
        """
        if not self.use_generate_api:
            return super().stream_complete(
                prompt,
                formatted=formatted,
            )

        request_kwargs: dict[str, object] = {}
        request_kwargs.update(
            getattr(self, '_model_kwargs', {}) or {},
        )

        payload: dict[str, object] = {
            'model': self.model,
            'prompt': prompt,
            'stream': True,
            'options': {
                'temperature': request_kwargs.get('temperature', 0.2),
                'num_predict': request_kwargs.get('num_predict', 768),
                'repeat_penalty': request_kwargs.get('repeat_penalty', 1.05),
                'top_p': request_kwargs.get('top_p', 0.9),
                'top_k': request_kwargs.get('top_k', 40),
                'num_ctx': request_kwargs.get('num_ctx'),
                'num_batch': request_kwargs.get('num_batch'),
            },
        }

        url = f"{self.base_url}/api/generate"

        # Stream results directly from within this function (no nested defs).
        accumulated_text = ''
        with requests.post(
            url,
            json=payload,
            stream=True,
            timeout=self.request_timeout,
        ) as resp:
            resp.raise_for_status()

            # Iterate over server-sent lines.
            for line in resp.iter_lines(decode_unicode=True):
                if not line:
                    continue
                # Each line is expected to be a JSON object.
                data = json.loads(line)  # type: dict[str, object]

                chunk = str(data.get('response', '') or '')
                accumulated_text += chunk

                yield CompletionResponse(
                    text=accumulated_text,
                    delta=chunk,
                    raw=data,
                )

    @llm_completion_callback()
    def chat(
        self,
        messages: Sequence[ChatMessage],
    ) -> ChatResponse:
        """Adapt a sequence of chat messages into a single completion call.

        The LlamaIndex chat API expects to call ``chat`` with a sequence of
        ``ChatMessage`` objects. This adapter concatenates those messages
        into a single prompt, calls ``complete`` (which will use the
        generate API) and returns a ChatResponse with the generated text.

        Args:
            messages: Sequence of :class:`ChatMessage` objects.

        Returns:
            A :class:`ChatResponse` containing an assistant message and the
            raw completion payload.
        """
        # Convert the chat messages into a simple role: content prompt.
        prompt_parts: list[str] = []
        for msg in messages:
            # MessageRole may be an Enum; attempt to obtain a stable string.
            role = getattr(msg.role, 'value', None) or str(msg.role)
            content = msg.content
            prompt_parts.append(f"{role}: {content}")

        prompt = '\n'.join(prompt_parts)

        # Call the underlying complete method directly bypassing the
        # extra decorator wrapper. __wrapped__ obtains the original
        # function.
        completion = self.complete.__wrapped__(
            self,
            prompt,
        )

        return ChatResponse(
            message=ChatMessage(
                role=MessageRole.ASSISTANT,
                content=completion.text,
            ),
            raw=completion.raw,
        )
