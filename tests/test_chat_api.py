import backend.database.db as database
from backend.api.chat import (
    SessionCreate,
    MessageCreate,
    create_session,
    save_message,
    get_messages,
    list_sessions,
    delete_session,
)


def test_chat_session_persists_messages(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE_PATH", tmp_path / "test.db")

    created = create_session(SessionCreate(title="RAG questions"))
    session_id = created["session_id"]

    saved = save_message(
        session_id,
        MessageCreate(
            role="user",
            content="What is hybrid search?"
        )
    )
    assert saved["saved"] is True

    save_message(
        session_id,
        MessageCreate(
            role="assistant",
            content="It combines lexical and semantic retrieval.",
            sources=[{"filename": "notes.pdf", "page_number": 2}]
        )
    )

    history = get_messages(session_id)
    assert len(history["messages"]) == 2
    assert history["messages"][0]["content"] == "What is hybrid search?"
    assert history["messages"][1]["sources"][0]["page_number"] == 2

    sessions = list_sessions()
    assert any(item["id"] == session_id for item in sessions["sessions"])

    deleted = delete_session(session_id)
    assert deleted["deleted"] is True
    assert not any(
        item["id"] == session_id
        for item in list_sessions()["sessions"]
    )
