# EduMate - AI-Powered Personal Learning Assistant:

EduMate is a Streamlit-based web application designed to assist students in understanding educational content by allowing them to upload study materials (PDFs), ask questions and receive detailed explanations from an AI-powered tutor, EduBot. Built with Google Generative AI, LangChain, and FAISS, EduMate offers a robust platform for managing study materials and engaging in interactive learning sessions.

Features:

User Authentication: Secure sign-up and login system with SQLite database and SHA-256 password hashing.

Study Material Management: Upload, view, and delete PDF-based study materials (e.g., textbooks, lecture notes).

Tutor Bot: Chat with EduBot to get explanations, summaries, or practice questions based on general knowledge or uploaded materials.

Study Material Bot: A Retrieval-Augmented Generation (RAG) system to query specific uploaded PDFs, providing context-aware responses.

Responsive UI: Streamlit interface with a sidebar menu for easy navigation and a wide layout for better readability.

Prerequisites:

Python 3.8 or higher
A Google Cloud account with access to the Google Generative AI API
A valid Google API key stored in a .env file

Installation:

Clone the Repository:
git clone <repository-url>
cd edumate


Set Up a Virtual Environment:
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate


Install Dependencies:

Install the required Python packages using the requirements.txt file or the following command:

pip install streamlit google-generativeai langchain-google-genai langchain-community PyPDF2 python-dotenv


Configure Environment Variables:

Create a .env file in the project root and add your Google API key:

GOOGLE_API_KEY=your-google-api-key


Run the Application:Start the Streamlit server:
streamlit run main.py

Open your browser and navigate to http://localhost:8501 to access EduMate.


Project Structure
edumate/
├── main.py                 # Main Streamlit application
├── .env                    # Environment variables (Google API key)
├── user_uploaded_files/    # Directory for storing uploaded PDFs
├── edumate.db              # SQLite database for user and file data
├── README.md               # This file
└── requirements.txt        # Python dependencies

Usage:

Landing Page:

View an overview of EduMate's features and instructions to get started.


Login/Signup:

Sign Up: Create an account by providing your first name, last name, date of birth, email, and password.
Login: Access your account using your email and password.
Logout: Clear your session and return to the login page.


Tutor Bot:

Chat with EduBot to ask general questions about educational topics.
Get clear explanations, examples, or analogies for complex concepts.
Avoid abusive or irrelevant inputs to maintain a productive conversation.


Study Material Bot:

Upload Study Material: Upload text-based PDFs (e.g., textbooks, notes) to the user_uploaded_files directory.
View File Parts: Extract and display the text content of uploaded PDFs.
Chat with Study Material Bot: Select an uploaded PDF and ask specific questions. EduBot uses a RAG system to provide answers based on the document's content.
Delete Files: Remove unwanted PDFs from your account.



Technical Details

Backend: SQLite for user authentication and file metadata storage.

AI Model: Google Generative AI (gemini-2.5-flash) for natural language processing and response generation.

Embeddings: Google Generative AI Embeddings (models/embedding-001) for vectorizing PDF content.

RAG System: Uses LangChain's RecursiveCharacterTextSplitter for text chunking and FAISS for vector storage and similarity search.

File Handling: Temporary file storage with tempfile to prevent file conflicts during uploads.

Security: Passwords are hashed using SHA-256 for secure storage.

Troubleshooting

FileExistsError: Ensure the application has write permissions for the user_uploaded_files directory. Run chmod -R 755 user_uploaded_files on macOS/Linux.

PDF Extraction Issues: Only text-based PDFs are supported. Scanned PDFs require OCR (not currently implemented).

API Errors: Verify your Google API key in the .env file and ensure your Google Cloud project has access to the Generative AI API.

Syntax Errors: Check that your Python environment matches the required version (3.8+) and all dependencies are installed correctly.

Contributing
Contributions are welcome! Please submit a pull request or open an issue for bug reports, feature requests, or improvements.

License
This project is licensed under the MIT License. See the LICENSE file for details.


Acknowledgments
Built with Streamlit, Google Generative AI, and LangChain.
Inspired by educational tools aiming to make learning accessible and interactive.
