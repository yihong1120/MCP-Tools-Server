from __future__ import annotations

from typing import Any

from llama_index.core import Settings
from llama_index.embeddings.ollama import OllamaEmbedding
from llama_index.llms.ollama import Ollama

from core.common.config import Settings as AppSettings
from core.rag.custom_ollama import CustomOllama

# Store signatures by settings instance id() to avoid global state
# while respecting frozen dataclass constraint. Using id() as key
# because Settings contains unhashable dict fields.
_settings_signatures: dict[int, tuple] = {}


def _compute_signature(
    use_custom_ollama: bool,
    llm_model: str,
    embed_model: str,
    base_url: str,
    request_timeout: float,
    options: dict[str, Any],
) -> tuple:
    # options to a deterministic tuple (sorted by key)
    opts_tuple = tuple(sorted(options.items(), key=lambda kv: kv[0]))
    return (
        use_custom_ollama,
        llm_model,
        embed_model,
        base_url,
        request_timeout,
        opts_tuple,
    )


def _merge_options(
    base: dict[str, Any],
    extra: dict[str, Any] | None,
) -> dict[str, Any]:
    merged = dict(base or {})
    if extra:
        merged.update({k: v for k, v in extra.items() if v is not None})
    return merged


def get_llm(
    settings: AppSettings,
    use_custom_ollama: bool = False,
    llm_model: str | None = None,
    base_url: str | None = None,
    request_timeout: float | None = None,
    extra_options: dict[str, Any] | None = None,
):
    """Build an Ollama or CustomOllama instance with unified options."""
    model = llm_model or settings.ollama_llm_model
    url = base_url or settings.ollama_base_url
    timeout = request_timeout or settings.ollama_request_timeout

    additional_kwargs = _merge_options(settings.llm_options, extra_options)

    if use_custom_ollama:
        return CustomOllama(
            model=model,
            base_url=url,
            request_timeout=timeout,
            use_generate_api=True,
            additional_kwargs=additional_kwargs,
        )
    else:
        return Ollama(
            model=model,
            base_url=url,
            request_timeout=timeout,
            additional_kwargs=additional_kwargs,
        )


def get_embed_model(
    settings: AppSettings,
    embed_model_name: str | None = None,
    base_url: str | None = None,
    request_timeout: float | None = None,
):
    """Build an OllamaEmbedding using settings or overrides."""
    model_name = embed_model_name or settings.ollama_embed_model
    url = base_url or settings.ollama_base_url
    timeout = request_timeout or 60.0
    return OllamaEmbedding(
        model_name=model_name,
        base_url=url,
        request_timeout=timeout,
    )


def apply_to_llamaindex(
    settings: AppSettings,
    use_custom_ollama: bool = False,
    llm_model: str | None = None,
    embed_model: str | None = None,
    base_url: str | None = None,
    request_timeout: float | None = None,
    extra_llm_options: dict[str, Any] | None = None,
    force: bool = False,
    apply_llm: bool = True,
) -> None:
    """Set Settings.llm and Settings.embed_model consistently.

    Applied across the app.
    """
    resolved_llm_model = llm_model or settings.ollama_llm_model
    resolved_embed_model = embed_model or settings.ollama_embed_model
    resolved_base_url = base_url or settings.ollama_base_url
    resolved_timeout = request_timeout or settings.ollama_request_timeout
    resolved_options = _merge_options(settings.llm_options, extra_llm_options)

    sig = _compute_signature(
        use_custom_ollama=use_custom_ollama,
        llm_model=resolved_llm_model,
        embed_model=resolved_embed_model,
        base_url=resolved_base_url,
        request_timeout=resolved_timeout,
        options=resolved_options,
    )

    # Idempotency guard: skip re-applying if nothing changed
    # Use dict keyed by id(settings) to avoid global state while
    # respecting frozen dataclass constraint
    settings_id = id(settings)
    last_sig = _settings_signatures.get(settings_id)
    if not force and last_sig == sig:
        return

    if apply_llm:
        Settings.llm = get_llm(
            settings,
            use_custom_ollama=use_custom_ollama,
            llm_model=resolved_llm_model,
            base_url=resolved_base_url,
            request_timeout=resolved_timeout,
            extra_options=resolved_options,
        )
    Settings.embed_model = get_embed_model(
        settings,
        embed_model_name=resolved_embed_model,
        base_url=resolved_base_url,
        request_timeout=resolved_timeout,
    )
    _settings_signatures[settings_id] = sig
