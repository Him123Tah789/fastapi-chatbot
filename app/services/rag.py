import json
import os
import re
import math
from typing import List, Dict, Tuple
from collections import defaultdict

from app.core.config import DOCUMENTS_FILE

STOP_WORDS = {
    'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
    'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
    'should', 'may', 'might', 'must', 'shall', 'can', 'need', 'to', 'of',
    'in', 'for', 'on', 'with', 'at', 'by', 'from', 'as', 'into', 'through',
    'during', 'before', 'after', 'above', 'below', 'between', 'under',
    'again', 'further', 'then', 'once', 'here', 'there', 'when', 'where',
    'why', 'how', 'all', 'each', 'few', 'more', 'most', 'other', 'some',
    'such', 'no', 'nor', 'not', 'only', 'own', 'same', 'so', 'than', 'too',
    'very', 'just', 'and', 'but', 'if', 'or', 'because', 'until', 'while',
    'this', 'that', 'these', 'those', 'it', 'its'
}


class RAGService:
    """RAG service for session-specific document Q&A"""

    def _load_documents(self, user_id: str, session_id: str) -> List[Dict]:
        if os.path.exists(DOCUMENTS_FILE):
            try:
                with open(DOCUMENTS_FILE, 'r', encoding='utf-8') as f:
                    all_docs = json.load(f)
                return [d for d in all_docs if d.get('user_id') == user_id and d.get('session_id') == session_id]
            except:
                pass
        return []

    def _tokenize(self, text: str) -> List[str]:
        words = re.findall(r'\b[a-zA-Z]{2,}\b', text.lower())
        return [w for w in words if w not in STOP_WORDS]

    def _compute_tf(self, tokens: List[str]) -> Dict[str, float]:
        tf = defaultdict(int)
        for token in tokens:
            tf[token] += 1
        max_freq = max(tf.values()) if tf else 1
        return {term: freq / max_freq for term, freq in tf.items()}

    def _build_index(self, documents: List[Dict]) -> Tuple[Dict, Dict]:
        if not documents:
            return {}, {}

        doc_freq = defaultdict(int)
        doc_tokens = []

        for doc in documents:
            tokens = self._tokenize(f"{doc.get('title', '')} {doc.get('content', '')}")
            doc_tokens.append(tokens)
            for token in set(tokens):
                doc_freq[token] += 1

        n_docs = len(documents)
        idf = {term: math.log(n_docs / (df + 1)) + 1 for term, df in doc_freq.items()}

        vectors = {}
        for i, doc in enumerate(documents):
            tf = self._compute_tf(doc_tokens[i])
            vectors[doc['id']] = {term: tf_val * idf.get(term, 0) for term, tf_val in tf.items()}

        return idf, vectors

    def _cosine_similarity(self, vec1: Dict[str, float], vec2: Dict[str, float]) -> float:
        common = set(vec1.keys()) & set(vec2.keys())
        if not common:
            return 0.0
        dot = sum(vec1[t] * vec2[t] for t in common)
        norm1 = math.sqrt(sum(v ** 2 for v in vec1.values()))
        norm2 = math.sqrt(sum(v ** 2 for v in vec2.values()))
        return dot / (norm1 * norm2) if norm1 and norm2 else 0.0

    def search(self, user_id: str, session_id: str, query: str, top_k: int = 3) -> List[Tuple[Dict, float]]:
        documents = self._load_documents(user_id, session_id)
        if not documents:
            return []

        idf, vectors = self._build_index(documents)

        query_tokens = self._tokenize(query)
        query_tf = self._compute_tf(query_tokens)
        query_vec = {term: tf_val * idf.get(term, 1) for term, tf_val in query_tf.items()}

        scores = []
        for doc in documents:
            score = self._cosine_similarity(query_vec, vectors.get(doc['id'], {}))
            if score > 0:
                scores.append((doc, score))

        scores.sort(key=lambda x: x[1], reverse=True)
        return scores[:top_k]

    def _split_into_sections(self, content: str) -> List[str]:
        lines = content.split('\n')
        sections = []
        current_lines = []
        current_header = ""

        header_patterns = [
            r'^(chapter|section|part)\s*\d*[:.]?\s*\w+',
            r'^#{1,3}\s+',
            r'^\d+\.\s+[A-Z]',
        ]

        for line in lines:
            line = line.strip()
            if not line:
                continue

            is_header = any(re.match(p, line, re.IGNORECASE) for p in header_patterns)

            if is_header:
                if current_lines:
                    text = current_header + '\n' + '\n'.join(current_lines) if current_header else '\n'.join(current_lines)
                    if len(text.strip()) > 20:
                        sections.append(text.strip())
                current_header = line
                current_lines = []
            else:
                current_lines.append(line)

        if current_lines or current_header:
            text = current_header + '\n' + '\n'.join(current_lines) if current_header else '\n'.join(current_lines)
            if len(text.strip()) > 20:
                sections.append(text.strip())

        return sections if sections else [content.strip()]

    def extract_answer(self, content: str, query: str, max_length: int = 400) -> str:
        sections = self._split_into_sections(content)
        if not sections:
            return content[:max_length] if content else "No content available."

        query_words = set(self._tokenize(query))
        if not query_words:
            return sections[0][:max_length]

        scored = []
        for section in sections:
            section_words = set(self._tokenize(section))
            overlap = len(query_words & section_words)
            if overlap > 0:
                score = (overlap * 100) + (overlap / max(len(section_words), 1))
                scored.append((section, score))

        if not scored:
            return sections[0][:max_length]

        scored.sort(key=lambda x: x[1], reverse=True)
        best = scored[0][0]
        return best[:max_length] if len(best) > max_length else best

    def _general_response(self, query: str) -> str:
        """Generate a helpful response for general queries without documents."""
        q = query.lower().strip()
        
        # Greetings
        greetings = ["hello", "hi", "hey", "hola", "good morning", "good afternoon", "good evening"]
        if q in greetings or any(q.startswith(g) for g in greetings):
            return "Hello! How can I help you today? You can ask me questions or upload documents for more specific answers."
        
        # Thanks
        if any(w in q for w in ["thank", "thanks", "thx"]):
            return "You're welcome! Let me know if you need anything else."
        
        # How are you
        if "how are you" in q or "how r u" in q:
            return "I'm doing great, thank you for asking! How can I assist you?"
        
        # What can you do
        if any(p in q for p in ["what can you do", "what do you do", "help me", "your capabilities"]):
            return "I can help you with:\n- Answering questions based on your uploaded documents\n- Providing information from text and PDF files\n- Managing multiple sessions with isolated document storage\n\nUpload a document to get started!"
        
        # Who are you
        if any(p in q for p in ["who are you", "what are you", "your name"]):
            return "I'm a RAG-based chatbot assistant. I can answer questions based on documents you upload to your session."
        
        # Goodbye
        if any(w in q for w in ["bye", "goodbye", "see you", "later"]):
            return "Goodbye! Feel free to come back anytime."
        
        # Default conversational response
        return f"I understand you're asking about '{query}'. For more accurate answers, please upload relevant documents to this session. I'll search through them to find the best information for you."

    def generate_response(self, user_id: str, session_id: str, query: str) -> str:
        results = self.search(user_id, session_id, query, top_k=3)

        # No documents - provide general response
        if not results:
            return self._general_response(query)

        relevant = [(doc, score) for doc, score in results if score >= 0.05]
        if not relevant:
            # Documents exist but no match - try general response or suggest rephrasing
            return f"I couldn't find relevant information for '{query}' in your documents. Try rephrasing or upload more relevant documents."

        relevant = relevant[:1] if relevant[0][1] > 0.25 else relevant[:2]

        parts = []
        for doc, _ in relevant:
            title = doc.get('title', 'Untitled')
            answer = self.extract_answer(doc.get('content', ''), query)
            if len(relevant) == 1:
                parts.append(f"From **{title}**:\n\n{answer}")
            else:
                parts.append(f"📄 **{title}**:\n{answer}")

        return '\n\n'.join(parts)


rag_service = RAGService()
