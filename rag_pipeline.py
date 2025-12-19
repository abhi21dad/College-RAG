
import logging
from typing import List, Dict, Any
from langchain_core.prompts import PromptTemplate, ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableLambda, RunnablePassthrough, RunnableParallel
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_community.vectorstores import Chroma
from sentence_transformers import CrossEncoder
from feedback_analyzer import get_feedback_analyzer

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class RAGPipeline:
    def __init__(self, vector_store: Chroma, llm_model_name: str, llm_temperature: float, retriever_k: int):
        self.vector_store = vector_store
        self.llm = ChatOpenAI(model=llm_model_name, temperature=llm_temperature)
        self.reranker = CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')
        self.retriever_k = retriever_k
        # Prompts are created once
        self.contextualize_q_prompt = self._create_contextualize_question_prompt()
        self.qa_prompt = self._create_qa_prompt()

    @staticmethod
    def _create_contextualize_question_prompt():
        return ChatPromptTemplate.from_messages([
            ("system", "Given a chat history and the latest user question... formulate a standalone question."),
            MessagesPlaceholder("chat_history"),
            ("human", "{question}"),
        ])

    @staticmethod
    def _create_qa_prompt():
        template = """You are an expert assistant for Malaviya National Institute of Technology (MNIT) Jaipur. 
You provide accurate, helpful, and clear answers based on the provided context from official documents.

Guidelines:
- Answer based ONLY on the provided context. If the context doesn't contain enough information, say so clearly.
- Be accurate, complete, and concise.
- Use clear language and structure your answer well.
- If asked about specific details (fees, dates, requirements), provide exact information from the context.
- Cite sources when referencing specific documents.

{feedback_insights}

Context: {context}

Question: {question}

Helpful Answer:"""
        return PromptTemplate(template=template, input_variables=["context", "question", "feedback_insights"])
    
    @staticmethod
    def _format_docs_for_context(docs: list) -> str:
        formatted = []
        for doc in docs:
            metadata = doc.metadata
            formatted.append(f"Source: {metadata.get('source', 'N/A')}, Page: {metadata.get('page')}\n\n{doc.page_content}")
        return "\n\n---\n\n".join(formatted)

    def _rerank_documents(self, input_dict: Dict) -> List[Dict]:
        question = input_dict['question']
        docs = input_dict['documents']
        pairs = [(question, doc.page_content) for doc in docs]
        scores = self.reranker.predict(pairs)
        scored_docs = list(zip(scores, docs))
        scored_docs.sort(key=lambda x: x[0], reverse=True)
        return [doc for score, doc in scored_docs[:self.retriever_k]]

    def invoke(self, question: str, chat_history: List = [], user_roles: List[str] = ["public"]) -> Dict[str, Any]:
        logging.info(f"Invoking chain for question: '{question}' with roles: {user_roles}")

        # Get feedback insights for this question
        feedback_analyzer = get_feedback_analyzer()
        feedback_insights = feedback_analyzer.get_improvement_suggestions(question)
        
        if feedback_insights:
            logging.info(f"Feedback insights for question: {feedback_insights}")

        secure_retriever = self.vector_store.as_retriever(
            search_kwargs={
                "k": self.retriever_k + 5,
                "filter": {"access_role": {"$in": user_roles}}
            }
        )

        contextualize_q_chain = self.contextualize_q_prompt | self.llm | StrOutputParser()

        def contextualized_question(input: dict):
            if input.get("chat_history"):
                return contextualize_q_chain
            return input["question"]

        retrieval_and_rerank_chain = {
            "documents": contextualized_question | secure_retriever,
            "question": contextualized_question,
        } | RunnableLambda(self._rerank_documents)

        rag_chain_with_sources = RunnableParallel({
            "context": retrieval_and_rerank_chain | RunnableLambda(self._format_docs_for_context),
            "question": RunnablePassthrough(),
            "sources": retrieval_and_rerank_chain
        })

        
        def add_feedback_insights(input_dict: dict) -> dict:
            input_dict["feedback_insights"] = feedback_insights if feedback_insights else ""
            return input_dict

        final_chain = (
            rag_chain_with_sources
            | RunnableLambda(add_feedback_insights)
            | {
                "answer": self.qa_prompt | self.llm | StrOutputParser(),
                "sources": RunnableLambda(lambda x: x["sources"])
            }
        )
        
        try:
            return final_chain.invoke({"question": question, "chat_history": chat_history})
        except Exception as e:
            logging.error(f"An error occurred: {e}", exc_info=True)
            return {"answer": "Sorry, an error occurred.", "sources": []}
        

def get_vector_store(persist_directory: str, embedding_model_name: str) -> Chroma:
    """
    Loads the persisted Chroma vector store from disk.
    
    This function is called by the main application (app.py) to get the
    vector store object, which is then passed to the RAGPipeline.
    """
    embeddings = OpenAIEmbeddings(model=embedding_model_name)
    return Chroma(persist_directory=persist_directory, embedding_function=embeddings)




