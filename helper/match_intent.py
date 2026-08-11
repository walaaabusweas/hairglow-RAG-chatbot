import re
import numpy as np
from typing import Tuple, Dict, List, Optional
from langchain_openai import OpenAIEmbeddings

INTENT_EXAMPLES: Dict[str, List[str]] = {
    "recommend_product": [
        "i suffer from dry hair", "hair loss solution", "damaged hair treatment",
        "best product for hair loss", "what do you recommend for frizzy hair",
        "شعر جاف ومتقصف", "عندي تساقط شعر شديد شو الحل"
    ],
    "ask_product_details": [
        "is it good for colored hair", "what does this product do", "does it have sulfates",
        "what are the ingredients", "how to use this item"
    ],
    "ask_delivery": [
        "how many days to arrive", "do you deliver to my city", "shipping time and costs"
    ],
    "make_order": [
        "i want two bottles", "send it to my address", "i want to order now", "buy this item"
    ],
    "check_order_status": [
        "has my order been confirmed", "is my order confirmed", "what is the status of my order",
        "whats the state for my order", "track my order", "check my order status"
    ]
}


class ProductionIntentMatcher:
    def __init__(self, threshold: float = 0.65):
        self.threshold = threshold
        self.embeddings_model = OpenAIEmbeddings(model="text-embedding-3-small")
        self.example_vectors: List[Tuple[str, np.ndarray]] = []
        self._build_vector_database()

    def _build_vector_database(self):
        all_texts = []
        all_intents = []
        for intent, examples in INTENT_EXAMPLES.items():
            for ex in examples:
                all_texts.append(ex)
                all_intents.append(intent)

        vectors = self.embeddings_model.embed_documents(all_texts)
        for intent, vec in zip(all_intents, vectors):
            norm_vec = np.array(vec) / np.linalg.norm(vec)
            self.example_vectors.append((intent, norm_vec))

    def predict_intent(self, user_text: str) -> Tuple[Optional[str], float]:
        clean_text = user_text.strip().lower()

        # 0. أولوية فحص حالة الطلب
        status_keywords = [
            r"\b(status|state|track|check|where is|is my order|has my order|confirmed\?)\b",
            r"\b(حالة|تأكد|تأكيد|استعلام|وين وصل|شو صار|اتأكد)\b"
        ]
        if any(re.search(p, clean_text) for p in status_keywords):
            return "check_order_status", 0.99

        # 1. الشحن والتوصيل
        delivery_keywords = [
            r"\b(delivery|shipping|deliver|ship)\b",
            r"\b(توصيل|شحن|بيوصل|مصاريف التوصيل|التوصيل لـ)\b"
        ]
        if any(re.search(p, clean_text) for p in delivery_keywords):
            return "ask_delivery", 0.99

        # 2. إنشاء طلب
        order_keywords = [
            r"\b(buy|i want to order|place order|make an order|order now)\b",
            r"\b(بدي اطلب|اشتري|طلب جديد|إنشاء طلب)\b"
        ]
        if any(re.search(p, clean_text) for p in order_keywords):
            return "make_order", 0.99

        # 3. التفاصيل والأسعار
        details_keywords = [
            r"\b(how much|price|cost|ingredients|how to use|details|good for|suitable|suitable for|is it good)\b",
            r"\b(كم|سعر|بكم|قديش|سعرها|المكونات|طريقة استخدام|تفاصيل|مناسب|بينفع|كويس الي)\b"
        ]
        if any(re.search(p, clean_text) for p in details_keywords):
            return "ask_product_details", 0.99

        # K-NN Matching
        user_vector = np.array(self.embeddings_model.embed_query(clean_text))
        user_vector = user_vector / np.linalg.norm(user_vector)

        best_intent = None
        max_score = -1.0

        for intent, vec in self.example_vectors:
            score = float(np.dot(user_vector, vec))
            if score > max_score:
                max_score = score
                best_intent = intent

        if max_score >= self.threshold:
            return best_intent, round(max_score, 2)

        return None, round(max_score, 2)


matcher = ProductionIntentMatcher()