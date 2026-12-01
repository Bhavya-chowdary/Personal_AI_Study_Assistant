
from langchain_text_splitters import RecursiveCharacterTextSplitter


text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=800,
    chunk_overlap=120,
    separators=["\n\n", "\n", ". ", " ", ""]
)


def create_chunks(extracted_pages):

    all_chunks = []

    for page in extracted_pages:

        page_text = page["page_text"]

        chunks = text_splitter.split_text(page_text)

        for chunk_index, chunk_text in enumerate(chunks):

            all_chunks.append({
                "page_number": page["page_number"],
                "chunk_index": chunk_index,
                "text": chunk_text
            })

    return all_chunks
