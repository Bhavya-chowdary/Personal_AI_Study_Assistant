
import streamlit as st
import requests


# ----------------------------------
# CONFIGURATION
# ----------------------------------

API_URL = "http://127.0.0.1:8000/api/v1"

st.set_page_config(
    page_title="AI StudyMate",
    page_icon="🎓",
    layout="wide"
)


# ----------------------------------
# SESSION STATE
# ----------------------------------

if "document_id" not in st.session_state:
    st.session_state.document_id = None

if "filename" not in st.session_state:
    st.session_state.filename = None

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

if "documents" not in st.session_state:
    st.session_state.documents = []

if "chat_session_id" not in st.session_state:
    st.session_state.chat_session_id = None


# ----------------------------------
# API HELPER
# ----------------------------------

def api_request(method, endpoint, **kwargs):

    try:
        response = requests.request(
            method,
            f"{API_URL}{endpoint}",
            timeout=180,
            **kwargs
        )

        response.raise_for_status()

        return response.json()

    except requests.exceptions.HTTPError as error:

        try:
            detail = response.json().get("detail", str(error))
        except Exception:
            detail = str(error)

        st.error(f"API Error: {detail}")

    except requests.exceptions.ConnectionError:
        st.error(
            "Cannot connect to FastAPI. "
            "Please start the backend server."
        )

    except requests.exceptions.Timeout:
        st.error("Request timed out. Please try again.")

    except requests.exceptions.RequestException as error:
        st.error(f"Request failed: {error}")

    return None


def fetch_documents():

    result = api_request("GET", "/documents")

    if result is not None:
        return result.get("documents", [])

    return []


def create_chat_session():
    result = api_request(
        "POST",
        "/chat/sessions",
        json={"title": "Study chat"}
    )
    return result.get("session_id") if result else None


def load_chat_messages(session_id):
    result = api_request(
        "GET",
        f"/chat/sessions/{session_id}/messages"
    )
    if result:
        return [
            {
                "role": item["role"],
                "content": item["content"],
                "sources": item.get("sources", [])
            }
            for item in result.get("messages", [])
        ]
    return []


def save_chat_message(role, content, sources=None):
    if st.session_state.chat_session_id is None:
        return
    api_request(
        "POST",
        f"/chat/sessions/{st.session_state.chat_session_id}/messages",
        json={
            "role": role,
            "content": content,
            "sources": sources or []
        }
    )


# ----------------------------------
# HEADER
# ----------------------------------

st.title("🎓 AI StudyMate")

st.caption(
    "Your personal academic knowledge assistant"
)

st.divider()


# ----------------------------------
# SIDEBAR: DOCUMENT MANAGEMENT
# ----------------------------------

with st.sidebar:

    st.header("📚 My Study Materials")

    # PDF upload
    uploaded_file = st.file_uploader(
        "Upload a PDF",
        type=["pdf"]
    )

    if st.button(
        "Upload PDF",
        use_container_width=True,
        disabled=uploaded_file is None
    ):

        with st.spinner("Uploading PDF..."):

            result = api_request(
                "POST",
                "/documents/upload",
                files={
                    "file": (
                        uploaded_file.name,
                        uploaded_file.getvalue(),
                        "application/pdf"
                    )
                }
            )

        if result:

            st.success("PDF uploaded successfully!")

            st.session_state.documents = fetch_documents()

            st.rerun()

    st.divider()

    # Document list
    st.subheader("My Uploaded Documents")

    if st.button(
        "🔄 Refresh Documents",
        use_container_width=True
    ):

        st.session_state.documents = fetch_documents()

    documents = st.session_state.documents

    selected_document_id = None
    selected_document = None

    if documents:

        document_options = {
            f"{doc['filename']} (ID: {doc['id']})": doc["id"]
            for doc in documents
        }

        selected_label = st.selectbox(
            "Select a document",
            options=list(document_options.keys()),
            key="doc_select"
        )

        selected_document_id = document_options[selected_label]

        selected_document = next(
            doc for doc in documents
            if doc["id"] == selected_document_id
        )

        # Store selected document
        st.session_state.document_id = selected_document_id
        st.session_state.filename = selected_document["filename"]

        st.divider()

        # Document details
        st.subheader("Selected Document")

        st.write(f"**Name:** {selected_document['filename']}")
        st.write(f"**Document ID:** {selected_document['id']}")
        st.write(f"**Status:** {selected_document['status']}")
        st.write(f"**Pages:** {selected_document['page_count']}")

        # Detailed information
        if st.button(
            "View Document Details",
            use_container_width=True
        ):

            details = api_request(
                "GET",
                f"/documents/{selected_document_id}"
            )

            if details:
                st.json(details)

        # Extract PDF
        if st.button(
            "Extract PDF Text",
            use_container_width=True
        ):

            with st.spinner("Extracting PDF text..."):

                result = api_request(
                    "POST",
                    f"/documents/{selected_document_id}/process"
                )

            if result:

                st.success("Text extraction completed!")

                st.session_state.documents = fetch_documents()

                st.rerun()

        # Generate embeddings
        if st.button(
            "Generate Embeddings & Index",
            use_container_width=True
        ):

            with st.spinner("Generating embeddings and indexing..."):

                result = api_request(
                    "POST",
                    f"/documents/{selected_document_id}/index"
                )

            if result:

                st.success("Document indexed successfully!")

                st.session_state.documents = fetch_documents()

                st.rerun()

        st.divider()

        # Delete document
        st.subheader("Delete Document")

        confirm_delete = st.checkbox(
            "I confirm that I want to delete this document."
        )

        if st.button(
            "Delete Selected Document",
            use_container_width=True,
            disabled=not confirm_delete
        ):

            result = api_request(
                "DELETE",
                f"/documents/{selected_document_id}"
            )

            if result:

                st.success(result.get("message", "Document deleted."))

                st.session_state.documents = fetch_documents()

                st.session_state.document_id = None
                st.session_state.filename = None

                st.session_state.pop("doc_select", None)

                st.rerun()

    else:

        st.info("No documents uploaded yet. Upload a PDF to get started.")


# ----------------------------------
# SIDEBAR: PERSISTENT CHAT HISTORY
# ----------------------------------

with st.sidebar:
    st.divider()
    st.subheader("💬 Chat History")

    sessions_result = api_request("GET", "/chat/sessions")
    sessions = sessions_result.get("sessions", []) if sessions_result else []

    if st.session_state.chat_session_id is None:
        st.session_state.chat_session_id = create_chat_session()
        st.session_state.chat_history = []

    session_options = {
        f"{item['title']} (#{item['id']})": item["id"]
        for item in sessions
    }

    if st.session_state.chat_session_id not in session_options.values():
        active_label = f"Current chat (#{st.session_state.chat_session_id})"
        session_options[active_label] = st.session_state.chat_session_id

    selected_chat_label = st.selectbox(
        "Previous conversations",
        options=list(session_options.keys()),
        key="chat_session_selector"
    )

    chosen_session_id = session_options[selected_chat_label]

    if chosen_session_id != st.session_state.chat_session_id:
        st.session_state.chat_session_id = chosen_session_id
        st.session_state.chat_history = load_chat_messages(chosen_session_id)
        st.rerun()

    if st.button("➕ New Chat", use_container_width=True):
        new_session_id = create_chat_session()
        if new_session_id:
            st.session_state.chat_session_id = new_session_id
            st.session_state.chat_history = []
            st.session_state.pop("chat_session_selector", None)
            st.rerun()


# ----------------------------------
# MAIN CHAT INTERFACE
# ----------------------------------

st.subheader("💬 Ask Your Study Materials")

document_scope = st.selectbox(
    "Search scope",
    [
        "Selected document",
        "All indexed documents"
    ]
)

st.caption(
    "The all-documents option searches across all indexed PDFs."
)


# ----------------------------------
# DISPLAY CHAT HISTORY
# ----------------------------------

for message in st.session_state.chat_history:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])

        if message.get("sources"):

            with st.expander("View Sources"):

                for source in message["sources"]:

                    st.write(
                        f"📄 {source['filename']} "
                        f"| Page {source['page_number']}"
                    )


# ----------------------------------
# CHAT INPUT
# ----------------------------------

question = st.chat_input(
    "Ask a question about your study materials..."
)


if question:

    if (
        document_scope == "Selected document"
        and selected_document_id is None
    ):

        st.warning("Please upload and select a PDF first.")

    else:

        # Add user question
        st.session_state.chat_history.append({
            "role": "user",
            "content": question
        })
        save_chat_message("user", question)

        with st.chat_message("user"):
            st.markdown(question)

        document_id = (
            selected_document_id
            if document_scope == "Selected document"
            else None
        )

        with st.chat_message("assistant"):

            with st.spinner("Searching and generating answer..."):

                result = api_request(
                    "POST",
                    "/ask",
                    json={
                        "question": question,
                        "top_k": 3,
                        "document_id": document_id
                    }
                )

            if result:

                answer = result["answer"]
                sources = result.get("sources", [])

                st.markdown(answer)

                if sources:

                    with st.expander("📚 View Sources"):

                        for source in sources:

                            st.write(
                                f"**{source['filename']}** "
                                f"| Page {source['page_number']}"
                            )

                else:

                    st.info("No relevant sources found.")

                st.session_state.chat_history.append({
                    "role": "assistant",
                    "content": answer,
                    "sources": sources
                })
                save_chat_message("assistant", answer, sources)


# ----------------------------------
# CHAT CONTROLS
# ----------------------------------

if st.session_state.chat_history:

    if st.button("Clear Chat History"):

        new_session_id = create_chat_session()
        if new_session_id:
            st.session_state.chat_session_id = new_session_id
            st.session_state.chat_history = []
            st.session_state.pop("chat_session_selector", None)
            st.rerun()
