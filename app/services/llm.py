from openai import OpenAI
from app.core.config import get_settings

class LLMService:
    def __init__(self) -> None:
        settings = get_settings()
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is not configured.")
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.chat_model = settings.openai_chat_model
        self.embedding_model = settings.openai_embedding_model

    def embed(self, texts: list[str]) -> list[list[float]]:
        response = self.client.embeddings.create(model=self.embedding_model, input=texts)
        return [item.embedding for item in response.data]

    def answer(self, messages: list[dict[str, str]]) -> str:
        response = self.client.chat.completions.create(
            model=self.chat_model,
            messages=messages,
            temperature=0.2,
        )
        return response.choices[0].message.content or "I could not generate an answer."

    def extract_booking(self, conversation: str) -> dict:
        response = self.client.chat.completions.create(
            model=self.chat_model,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": (
                    "Extract interview booking details from the conversation. Return JSON with exactly these keys: "
                    "booking_intent (boolean), candidate_name (string or null), email (string or null), "
                    "interview_date (YYYY-MM-DD or null), interview_time (HH:MM 24-hour or null). "
                    "Only set booking_intent true if the user clearly asks to book/schedule an interview. "
                    "Never invent missing values. Use the full conversation for details."
                )},
                {"role": "user", "content": conversation},
            ],
        )
        import json
        content = response.choices[0].message.content or "{}"
        return json.loads(content)
