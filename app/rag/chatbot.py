import os
from pathlib import Path
from flask import current_app
from langchain_core.documents import Document
from langchain_text_splitters import CharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from app.models.models import TouristPlace, WeatherData

# ---------------------------------------------------------------------------
# Helper: try to import Groq LangChain integration
# ---------------------------------------------------------------------------
try:
    from langchain_groq import ChatGroq
    _GROQ_AVAILABLE = True
except ImportError:
    _GROQ_AVAILABLE = False

# ---------------------------------------------------------------------------
# Helper: lightweight local embeddings using sklearn TF-IDF (no GPU / API needed)
# These are used to build a FAISS-compatible dense store via a TF-IDF bridge
# when a proper embedding model is unavailable.
# ---------------------------------------------------------------------------

class RAGAssistant:
    """
    RAG Chatbot using LangChain, Groq (llama-3.3-70b-versatile), and FAISS.
    Falls back to a local TF-IDF search when GROQ_API_KEY is not configured.
    """

    def __init__(self):
        self.vectorstore = None
        self.retriever = None
        self.qa_chain = None
        self.initialized = False

        # Local fallback variables
        self.documents = []
        self.tfidf_vectorizer = None
        self.tfidf_matrix = None

    # ------------------------------------------------------------------
    # Build knowledge base from DB
    # ------------------------------------------------------------------
    def _build_docs(self):
        places = TouristPlace.query.all()
        if not places:
            print("No places to index for RAG.")
            return []

        docs = []
        for p in places:
            weather_profiles = WeatherData.query.filter_by(place_id=p.id).all()
            weather_text = ", ".join(
                [
                    f"in {w.season} (temp avg {w.temp_avg}°C, humidity {w.humidity}%, rainfall {w.rainfall}mm)"
                    for w in weather_profiles
                ]
            )

            content = (
                f"Attraction Name: {p.name}\n"
                f"City: {p.city.name}\n"
                f"State: {p.city.state.name}\n"
                f"Category: {p.category}\n"
                f"Rating: {p.rating} Stars\n"
                f"Entry Fee: ₹{p.entry_fee} (Ticket Price)\n"
                f"Timings: {p.timings}\n"
                f"Weather Profiles: {weather_text}\n"
                f"Description: {p.description}\n"
                f"History: {p.history}\n"
            )
            doc = Document(
                page_content=content,
                metadata={"name": p.name, "id": p.id, "city": p.city.name},
            )
            docs.append(doc)

        return docs

    # ------------------------------------------------------------------
    # Initialise
    # ------------------------------------------------------------------
    def initialize(self):
        docs = self._build_docs()
        if not docs:
            return False

        self.documents = docs

        # ---- Try Groq-powered pipeline ----
        api_key = os.environ.get("GROQ_API_KEY", "")
        model   = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")

        if api_key and _GROQ_AVAILABLE:
            try:
                # Groq has no embeddings endpoint → use TF-IDF FAISS bridge for retrieval,
                # then Groq LLM for answer generation.
                self._init_tfidf(docs)

                llm = ChatGroq(
                    api_key=api_key,
                    model_name=model,
                    temperature=0.2,
                )

                prompt = ChatPromptTemplate.from_template(
                    "You are a helpful travel assistant specializing in Indian tourism.\n"
                    "Use the following context from our tourism database to answer the question if it is relevant:\n\n"
                    "Context:\n{context}\n\n"
                    "If the context is empty or does not contain information about the user's question, "
                    "answer the question using your own general knowledge of Indian tourism. "
                    "In this case, friendly mention that the place is not in the database, but provide a helpful description/guidance anyway.\n\n"
                    "Question: {question}\n\n"
                    "Provide a friendly, informative answer focused on travel guidance."
                )

                self.qa_chain = prompt | llm | StrOutputParser()
                self.initialized = True
                print(f"RAG Assistant initialized with Groq ({model}) + TF-IDF retrieval.")
                return True

            except Exception as e:
                print(f"Error initializing Groq RAG, falling back to local search: {e}")

        # ---- Offline TF-IDF fallback ----
        self._init_tfidf(docs)
        self.initialized = True
        print(
            f"RAG Assistant initialized in offline Local Search mode "
            f"with {len(self.documents)} documents."
        )
        return True

    def _init_tfidf(self, docs):
        """Build TF-IDF index over documents (used for retrieval in both modes)."""
        custom_stops = {
            "attraction", "name", "city", "state", "category", "rating", "stars",
            "entry", "fee", "ticket", "price", "timings", "weather", "profiles",
            "description", "history", "average", "avg", "temp", "humidity", "rainfall"
        }
        from sklearn.feature_extraction import text
        stop_words = list(text.ENGLISH_STOP_WORDS.union(custom_stops))
        self.tfidf_vectorizer = TfidfVectorizer(stop_words=stop_words)
        doc_contents = [d.page_content for d in docs]
        self.tfidf_matrix = self.tfidf_vectorizer.fit_transform(doc_contents)

    # ------------------------------------------------------------------
    # Retrieve top-k docs via TF-IDF
    # ------------------------------------------------------------------
    def _retrieve(self, question, k=3):
        if self.tfidf_vectorizer is None or self.tfidf_matrix is None:
            return []
        q_vec = self.tfidf_vectorizer.transform([question])
        sims  = cosine_similarity(q_vec, self.tfidf_matrix).flatten()
        top_indices = sims.argsort()[::-1]
        matched = [self.documents[i] for i in top_indices[:k] if sims[i] > 0.10]
        return matched

    # ------------------------------------------------------------------
    # Query
    # ------------------------------------------------------------------
    def query(self, question):
        if not self.initialized:
            self.initialize()

        matched_docs = self._retrieve(question)

        # ---- Groq LLM answer ----
        if self.qa_chain:
            try:
                context_str = "\n\n".join([d.page_content for d in matched_docs])
                answer = self.qa_chain.invoke({"context": context_str, "question": question})
                return answer, matched_docs
            except Exception as e:
                print(f"Groq chain error, falling back to local: {e}")

        # ---- Local text-only answer ----
        if not self.documents:
            return (
                "I'm sorry, my knowledge base is empty. Please verify the database is seeded.",
                [],
            )

        if matched_docs:
            response_text = "**[Offline Assistant Mode]** Here is information based on tourist attractions in India:\n\n"
            for doc in matched_docs:
                lines    = doc.page_content.split("\n")
                name     = lines[0].replace("Attraction Name: ", "")
                city     = lines[1].replace("City: ", "")
                category = lines[3].replace("Category: ", "")
                fee      = lines[5].replace("Entry Fee: ", "")
                timings  = lines[6].replace("Timings: ", "")
                desc     = lines[8].replace("Description: ", "")

                response_text += f"🏛️ **{name}** ({category}) in {city}\n"
                response_text += f"⏱️ *Timings:* {timings} | 🎟️ *Ticket:* {fee}\n"
                response_text += f"📖 *Description:* {desc}\n\n"

            response_text += (
                "*(Note: Set a valid `GROQ_API_KEY` in your `.env` file for conversational AI responses.)*"
            )
            return response_text, matched_docs
        else:
            return (
                "I couldn't find relevant details for your question. "
                "Try asking about entry fees in Agra, places in Delhi, or what to see in Rajasthan!",
                [],
            )


# Global RAG Instance
_rag = RAGAssistant()


def query_rag_assistant(question):
    return _rag.query(question)
