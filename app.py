from flask import Flask, render_template, request, jsonify
import pymupdf
import pytesseract
from PIL import Image
import os
import io
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from google import genai
from dotenv import load_dotenv


# ============================================================
# LOAD ENVIRONMENT VARIABLES
# ============================================================

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise RuntimeError(
        "GEMINI_API_KEY is not set. "
        "Please check your .env file."
    )


# ============================================================
# GEMINI CLIENT
# ============================================================

client = genai.Client(
    api_key=api_key
)


# ============================================================
# FLASK APP
# ============================================================

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# Maximum uploaded file size = 10 MB
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

os.makedirs(
    UPLOAD_FOLDER,
    exist_ok=True
)


# ============================================================
# ALLOWED FILE TYPES
# ============================================================

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".png",
    ".jpg",
    ".jpeg"
}


# ============================================================
# LARGE DOCUMENT SETTINGS
# ============================================================

# If extracted text is below this value,
# send it directly to Gemini.

MAX_TEXT_LENGTH = 60000


# Number of characters in each large-document chunk.

CHUNK_SIZE = 40000


# Number of Gemini requests that can run simultaneously.

MAX_WORKERS = 3


# ============================================================
# HOME PAGE
# ============================================================

@app.route("/")
def home():

    return render_template(
        "index.html"
    )


# ============================================================
# FILE VALIDATION
# ============================================================

def is_allowed_file(filename):

    extension = os.path.splitext(
        filename
    )[1].lower()

    return extension in ALLOWED_EXTENSIONS


# ============================================================
# SUMMARY INSTRUCTIONS
# ============================================================

def get_summary_instruction(length):

    if length == "short":

        return """
Create a SHORT summary.

Requirements:

- Write exactly 3-4 sentences.
- Include only the most important information.
- Do not include minor details.
- Keep the summary concise and easy to understand.
- Provide exactly 3 key points.
- Each key point should be one concise sentence.
"""


    if length == "medium":

        return """
Create a MEDIUM summary.

Requirements:

- Write 2-3 well-developed paragraphs.
- Explain the main ideas and important supporting details.
- Include important facts, requirements, examples,
  or conclusions when relevant.
- Provide exactly 5 key points.
- Each key point should communicate an important idea.
- The medium summary must contain noticeably more
  information than the short summary.
"""


    if length == "long":

        return """
Create a LONG summary.

Requirements:

- Write 4-6 detailed paragraphs.
- Cover the major ideas and important supporting information.
- Include relevant facts, requirements, examples,
  conclusions, and useful details.
- Do not unnecessarily repeat information.
- Provide exactly 8 key points.
- Each key point should communicate a meaningful
  piece of information.
- The long summary must be substantially more detailed
  than the medium summary.
"""


    return """
Create a MEDIUM summary.

Requirements:

- Write 2-3 well-developed paragraphs.
- Provide exactly 5 key points.
"""


# ============================================================
# GENERATE FINAL SUMMARY
# ============================================================

def generate_summary(text, length):

    instruction = get_summary_instruction(
        length
    )


    prompt = f"""
You are a professional document summarization assistant.

Your task is to summarize the document provided below.

{instruction}

IMPORTANT:

- Base the summary ONLY on information present
  in the document.
- Do not invent facts.
- Do not add outside information.
- Do not mention that you are an AI.
- Do not mention these instructions.
- Avoid unnecessary repetition.

Return your response EXACTLY in this format:

SUMMARY:
[Your summary here]

KEY POINTS:
- [Key point 1]
- [Key point 2]
- [Key point 3]
- Continue according to the requested number of key points.

DOCUMENT:
{text}
"""


    print(
        f"Sending {len(text):,} characters to Gemini..."
    )


    try:

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )


    except Exception as e:

        print("\n========================================")
        print("GEMINI ERROR - generate_summary()")
        print("========================================")
        print("ERROR TYPE:", type(e).__name__)
        print("ERROR:", str(e))
        print("========================================\n")

        raise


    if not response.text:

        raise RuntimeError(
            "Gemini returned an empty response."
        )


    return response.text


# ============================================================
# SUMMARIZE ONE LARGE-DOCUMENT CHUNK
# ============================================================

def summarize_chunk(
    text,
    chunk_number,
    total_chunks
):

    prompt = f"""
You are analyzing section {chunk_number}
of {total_chunks} of a larger document.

Create a concise intermediate summary of this section.

Focus on:

- Main ideas
- Important facts
- Important requirements
- Important conclusions
- Useful supporting details
- Important examples

Do not invent information.

This is an intermediate summary that will later be
combined with summaries from other sections.

Keep it concise.

Return approximately 100-150 words.

SECTION:
{text}
"""


    try:

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )


    except Exception as e:

        print("\n========================================")
        print(
            f"GEMINI ERROR - CHUNK {chunk_number}"
        )
        print("========================================")
        print("ERROR TYPE:", type(e).__name__)
        print("ERROR:", str(e))
        print("========================================\n")

        raise


    if not response.text:

        raise RuntimeError(
            f"Gemini returned an empty response "
            f"for chunk {chunk_number}."
        )


    return response.text


# ============================================================
# SPLIT TEXT INTO CHUNKS
# ============================================================

def split_text(
    text,
    chunk_size=CHUNK_SIZE
):

    chunks = []

    start = 0


    while start < len(text):

        end = start + chunk_size


        # Try to finish at a space so that
        # words are not unnecessarily split.

        if end < len(text):

            space = text.rfind(
                " ",
                start,
                end
            )


            if space > start:

                end = space


        chunk = text[
            start:end
        ].strip()


        if chunk:

            chunks.append(
                chunk
            )


        start = end


    return chunks


# ============================================================
# LARGE DOCUMENT SUMMARY
# ============================================================

def generate_large_document_summary(
    text,
    length
):

    chunks = split_text(
        text
    )


    total_chunks = len(
        chunks
    )


    print("\n========================================")
    print("LARGE DOCUMENT PROCESSING")
    print("========================================")
    print(
        f"Characters: {len(text):,}"
    )
    print(
        f"Chunks: {total_chunks}"
    )
    print(
        f"Parallel workers: {MAX_WORKERS}"
    )
    print("========================================\n")


    chunk_summaries = [
        None
    ] * total_chunks


    # ========================================================
    # PROCESS CHUNKS IN PARALLEL
    # ========================================================

    with ThreadPoolExecutor(
        max_workers=MAX_WORKERS
    ) as executor:


        futures = {

            executor.submit(
                summarize_chunk,
                chunk,
                index + 1,
                total_chunks
            ): index

            for index, chunk
            in enumerate(chunks)

        }


        completed = 0


        for future in as_completed(
            futures
        ):

            index = futures[
                future
            ]


            try:

                chunk_summaries[
                    index
                ] = future.result()


                completed += 1


                print(
                    f"Completed chunk "
                    f"{completed}/{total_chunks}"
                )


            except Exception as e:

                print(
                    f"Chunk {index + 1} failed."
                )

                raise e


    # ========================================================
    # REMOVE EMPTY SUMMARIES
    # ========================================================

    valid_summaries = [

        summary

        for summary
        in chunk_summaries

        if summary

    ]


    if not valid_summaries:

        raise RuntimeError(
            "No intermediate summaries were generated."
        )


    # ========================================================
    # COMBINE INTERMEDIATE SUMMARIES
    # ========================================================

    combined_text = "\n\n".join(
        valid_summaries
    )


    print("\nAll chunks summarized.")

    print(
        f"Combined summary length: "
        f"{len(combined_text):,} characters"
    )

    print(
        "Generating final summary..."
    )


    # ========================================================
    # FINAL SUMMARY
    # ========================================================

    return generate_summary(
        combined_text,
        length
    )


# ============================================================
# EXTRACT NORMAL PDF TEXT
# ============================================================

def extract_pdf_text(file_path):

    document = pymupdf.open(
        file_path
    )

    text_parts = []


    try:

        for page in document:

            page_text = page.get_text()


            if page_text:

                text_parts.append(
                    page_text
                )


    finally:

        document.close()


    return "\n".join(
        text_parts
    )


# ============================================================
# OCR SCANNED PDF
# ============================================================

def extract_scanned_pdf_text(
    file_path
):

    document = pymupdf.open(
        file_path
    )

    text_parts = []


    try:

        total_pages = len(
            document
        )


        print(
            f"Starting OCR for "
            f"{total_pages} pages..."
        )


        for page_number, page in enumerate(
            document,
            start=1
        ):

            print(
                f"OCR page "
                f"{page_number}/{total_pages}"
            )


            pix = page.get_pixmap()


            image_bytes = pix.tobytes(
                "png"
            )


            image = Image.open(
                io.BytesIO(
                    image_bytes
                )
            )


            page_text = pytesseract.image_to_string(
                image
            )


            if page_text:

                text_parts.append(
                    page_text
                )


    finally:

        document.close()


    return "\n".join(
        text_parts
    )


# ============================================================
# OCR IMAGE
# ============================================================

def extract_image_text(
    file_path
):

    image = Image.open(
        file_path
    )


    text = pytesseract.image_to_string(
        image
    )


    return text


# ============================================================
# SUMMARIZE ROUTE
# ============================================================

@app.route(
    "/summarize",
    methods=["POST"]
)
def summarize():

    file_path = None


    try:

        # ====================================================
        # CHECK FILE
        # ====================================================

        if "file" not in request.files:

            return jsonify({
                "error":
                    "Please select a document first."
            }), 400


        file = request.files[
            "file"
        ]


        if not file.filename:

            return jsonify({
                "error":
                    "Please select a document first."
            }), 400


        # ====================================================
        # CHECK FILE TYPE
        # ====================================================

        if not is_allowed_file(
            file.filename
        ):

            return jsonify({
                "error":
                    "Unsupported file type. "
                    "Please upload a PDF, PNG, JPG or JPEG file."
            }), 400


        # ====================================================
        # SUMMARY LENGTH
        # ====================================================

        length = request.form.get(
            "length",
            "medium"
        )


        if length not in {
            "short",
            "medium",
            "long"
        }:

            length = "medium"


        # ====================================================
        # SAFE UNIQUE FILE NAME
        # ====================================================

        original_name = os.path.basename(
            file.filename
        )


        unique_name = (
            str(
                int(
                    time.time() * 1000
                )
            )
            + "_"
            + original_name
        )


        file_path = os.path.join(
            app.config["UPLOAD_FOLDER"],
            unique_name
        )


        # ====================================================
        # SAVE FILE
        # ====================================================

        file.save(
            file_path
        )


        # ====================================================
        # CHECK EMPTY FILE
        # ====================================================

        file_size = os.path.getsize(
            file_path
        )


        if file_size == 0:

            return jsonify({
                "error":
                    "The uploaded file is empty. "
                    "Please choose another file."
            }), 400


        filename = original_name.lower()


        print("\n========================================")
        print("NEW DOCUMENT")
        print("========================================")
        print("File:", original_name)
        print(
            f"Size: {file_size / (1024 * 1024):.2f} MB"
        )
        print("Summary length:", length)
        print("========================================\n")


        # ====================================================
        # PDF
        # ====================================================

        if filename.endswith(
            ".pdf"
        ):

            print(
                "Extracting PDF text..."
            )


            try:

                text = extract_pdf_text(
                    file_path
                )


            except Exception as e:

                print(
                    "PDF extraction error:",
                    str(e)
                )


                return jsonify({
                    "error":
                        "The PDF could not be opened. "
                        "It may be corrupted."
                }), 400


            print(
                f"Extracted "
                f"{len(text):,} characters."
            )


            # =================================================
            # SCANNED PDF FALLBACK
            # =================================================

            if not text.strip():

                print(
                    "No selectable text found."
                )

                print(
                    "Starting OCR..."
                )


                try:

                    text = extract_scanned_pdf_text(
                        file_path
                    )


                except Exception as e:

                    print(
                        "OCR error:",
                        str(e)
                    )


                    return jsonify({
                        "error":
                            "The PDF could not be processed "
                            "using OCR."
                    }), 400


        # ====================================================
        # IMAGE
        # ====================================================

        elif filename.endswith(
            (
                ".png",
                ".jpg",
                ".jpeg"
            )
        ):

            print(
                "Processing image with OCR..."
            )


            try:

                image = Image.open(
                    file_path
                )


                image.verify()


                text = extract_image_text(
                    file_path
                )


            except Exception as e:

                print(
                    "Image processing error:",
                    str(e)
                )


                return jsonify({
                    "error":
                        "The image could not be processed. "
                        "Please upload a valid PNG or JPG image."
                }), 400


            print(
                f"OCR extracted "
                f"{len(text):,} characters."
            )


        # ====================================================
        # CHECK EXTRACTED TEXT
        # ====================================================

        if not text.strip():

            return jsonify({
                "error":
                    "No readable text was found in this document. "
                    "Please upload a clearer document or image."
            }), 400


        print(
            f"\nFinal text length: "
            f"{len(text):,} characters."
        )


        # ====================================================
        # GENERATE SUMMARY
        # ====================================================

        try:

            if len(text) <= MAX_TEXT_LENGTH:

                print(
                    "Using direct Gemini summarization..."
                )


                result = generate_summary(
                    text,
                    length
                )


            else:

                print(
                    "Large document detected."
                )


                result = generate_large_document_summary(
                    text,
                    length
                )


        except Exception as e:

            # =================================================
            # SHOW ACTUAL GEMINI ERROR
            # =================================================

            print("\n")
            print("==========================================")
            print("ACTUAL AI SUMMARY ERROR")
            print("==========================================")
            print(
                "ERROR TYPE:",
                type(e).__name__
            )
            print(
                "ERROR MESSAGE:",
                str(e)
            )
            print("==========================================")
            print("\n")


            return jsonify({
                "error":
                    "The AI summary could not be generated. "
                    "Please try again."
            }), 500


        # ====================================================
        # CHECK RESULT
        # ====================================================

        if not result:

            return jsonify({
                "error":
                    "Gemini returned an empty summary."
            }), 500


        # ====================================================
        # SUCCESS
        # ====================================================

        print(
            "\nSummary generated successfully."
        )


        return jsonify({
            "result":
                result
        })


    # ========================================================
    # OUTER ERROR HANDLER
    # ========================================================

    except Exception as e:

        print("\n")
        print("==========================================")
        print("ACTUAL APPLICATION ERROR")
        print("==========================================")
        print(
            "ERROR TYPE:",
            type(e).__name__
        )
        print(
            "ERROR MESSAGE:",
            str(e)
        )
        print("==========================================")
        print("\n")


        return jsonify({
            "error":
                "Something went wrong while processing "
                "your document. Please try again."
        }), 500


    # ========================================================
    # DELETE TEMPORARY FILE
    # ========================================================

    finally:

        if (
            file_path
            and
            os.path.exists(
                file_path
            )
        ):

            try:

                os.remove(
                    file_path
                )


            except Exception as e:

                print(
                    "Could not delete temporary file:",
                    str(e)
                )


# ============================================================
# FILE TOO LARGE
# ============================================================

@app.errorhandler(413)
def file_too_large(error):

    return jsonify({
        "error":
            "File is too large. "
            "Please upload a file smaller than 10 MB."
    }), 413


# ============================================================
# GENERAL FLASK ERROR HANDLER
# ============================================================

@app.errorhandler(Exception)
def handle_unexpected_error(error):

    print("\n")
    print("==========================================")
    print("UNHANDLED FLASK ERROR")
    print("==========================================")
    print(
        "ERROR TYPE:",
        type(error).__name__
    )
    print(
        "ERROR MESSAGE:",
        str(error)
    )
    print("==========================================")
    print("\n")


    # Preserve HTTP error responses where possible.

    status_code = getattr(
        error,
        "code",
        500
    )


    return jsonify({
        "error":
            "An unexpected server error occurred. "
            "Please try again."
    }), status_code


# ============================================================
# RUN APPLICATION
# ============================================================

if __name__ == "__main__":

    app.run(
        debug=True
    )