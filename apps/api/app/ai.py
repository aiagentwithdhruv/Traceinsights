from typing import List, Dict, Any

from openai import OpenAI

from .config import settings


class EmbeddingClient:
    def embed(self, texts: List[str]) -> List[List[float]]:
        raise NotImplementedError()


class OpenAIEmbeddingClient(EmbeddingClient):
    def __init__(self) -> None:
        self.client = OpenAI(api_key=settings.openai_api_key)

    def embed(self, texts: List[str]) -> List[List[float]]:
        response = self.client.embeddings.create(
            model=settings.embedding_model,
            input=texts,
        )
        return [item.embedding for item in response.data]


class LLMClient:
    def label_cluster(self, prompt: str) -> Dict[str, Any]:
        raise NotImplementedError()

    def judge_frustration(self, prompt: str) -> float:
        raise NotImplementedError()


class OpenAILLMClient(LLMClient):
    def __init__(self) -> None:
        self.client = OpenAI(api_key=settings.openai_api_key)

    def label_cluster(self, prompt: str) -> Dict[str, Any]:
        response = self.client.chat.completions.create(
            model=settings.openai_model,
            messages=[
                {"role": "system", "content": "Return only valid JSON."},
                {"role": "user", "content": prompt},
            ],
        )
        return {"text": response.choices[0].message.content or ""}

    def judge_frustration(self, prompt: str) -> float:
        response = self.client.chat.completions.create(
            model=settings.openai_model,
            messages=[
                {"role": "system", "content": "Return a single number between 0 and 1."},
                {"role": "user", "content": prompt},
            ],
        )
        text = (response.choices[0].message.content or "").strip()
        try:
            value = float(text)
        except ValueError:
            value = 0.5
        return max(0.0, min(1.0, value))


embedding_client = OpenAIEmbeddingClient()
llm_client = OpenAILLMClient()
