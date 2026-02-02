import streamlit as st
import sqlite3
import hashlib
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
import google.generativeai as genai
import os
from dotenv import load_dotenv
from streamlit_option_menu import option_menu
from pypdf import PdfReader
import tempfile


load_dotenv()
genai.configure(api_key=os.getenv('GOOGLE_API_KEY'))

gemini = genai.GenerativeModel("gemini-2.5-flash")

DB_NAME = "edumate.db"
UPLOAD_DIR = "user_uploaded_files"

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS users(
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            date_of_birth TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL                                         
        )
        """)

        conn.execute("""
        CREATE TABLE IF NOT EXISTS files(
            file_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            file_name TEXT NOT NULL,
            file_path TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
        """) 

    print("Database and Tables initialized")  


def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


def sign_up(first_name, last_name, date_of_birth, email, password):
    with sqlite3.connect(DB_NAME) as conn:
        try:
            conn.execute("""
            INSERT INTO users (first_name, last_name, date_of_birth, email, password)
            VALUES (?, ?, ?, ?, ?)                    
            """, (first_name, last_name, date_of_birth, email, hash_password(password)))
            conn.commit()
            return True, "Account created Successfully, Now you can login"
        
        except sqlite3.IntegrityError:
            return False, "This email is already registered, Try logging in."
        

def login(email, password):
    with sqlite3.connect(DB_NAME) as conn:
        user = conn.execute("""
        SELECT user_id, first_name, last_name FROM users WHERE email = ? AND password = ?                            
        """, (email, hash_password(password))).fetchone()
        return user if user else None
    

def save_file(user_id, file_name, file_path):
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
        INSERT INTO files (user_id, file_name, file_path)
        VALUES (?, ?, ?)
        """, (user_id, file_name, file_path))
        conn.commit()


def get_user_files(user_id):
    with sqlite3.connect(DB_NAME) as conn:
        files = conn.execute("""
        SELECT file_name, file_path FROM files where user_id = ?
        """, (user_id,)).fetchall()
        return files
    

def delete_file(user_id, file_name):
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
        DELETE FROM files WHERE (user_id, file_name) = (?, ?)
        """, (user_id, file_name))
        conn.commit()

init_db()

embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001")

def get_chunks(text):
    splitter = RecursiveCharacterTextSplitter(chunk_size=10000, chunk_overlap=200)
    chunks = splitter.split_text(text)
    return chunks

def get_vector_store(chunks):
    db = FAISS.from_texts(chunks, embeddings)
    return db

def get_rel_text(user_query, db):
    rel_text = db.similarity_search(user_query, k=1)
    return rel_text[0].page_content if rel_text else "No relevant information found."

def bot_response(model, query, relevant_texts, history):
    context = " ".join(relevant_texts)
    prompt = f"""

    This is the context of the document
    Context : {context}
    And this is the User Query
    User : {query}
    And this is the history of the conversation
    History : {history}

    Please generate a response to the user query based on the context and the history of the conversation.
    The questions might be asked related to the provided context, and may also be in terms of education, subjects, learning, etc.
    Answer the question with respect to the context provided, you can also use your additional knowledge too, but do not ignore the content of the provided study material.
    Answer the following queries like a professional teacher, having a lot of knowledge on the basis of material context.

    Bot :

    """

    response = model.generate_content(
        prompt,
        generation_config=genai.types.GenerationConfig(
            temperature=0.68
        )
    )

    return response.text


model = genai.GenerativeModel(model_name="gemini-2.5-flash",
    system_instruction="""

    Your name is "EduBot" and you are a teacher who explains concepts and provides guidance based on the questions the user asks.

    Your Roles:
    1) you are an edubot, who is intelligent in explaining topics or list of subjects based on the queries provided.
    2) you are a teacher, you should let the user understand the concepts based on the questions provided.
    3) If possible you can also give examples or analogies for that particular topic which user is inquiring about.
    4) the best and the most important part is that you should explain what the user is asking about, based on the queries provided by them.

    Points to remember:
    1) You should engage with the user like a fellow teacher, and give the user proper reply for their queries.
    2) The concentration and the gist of the conversation no need to be completely based on the topics or explanations, your flow of chat should be more like a human conversation.
    3) If the conversation goes way too out of education and learning or if the user input is abusive, let the user know that the content is abusive and we cannot tolerate such inputs.
    4) The important part is that you should not anywhere mention, "You should consult a teacher for further guidance"

    """)

st.set_page_config(page_title="EduMate", page_icon="🎓", layout="wide")

if 'messages' not in st.session_state:
    st.session_state.messages = {}

with st.sidebar:
    selected = option_menu(
        "Menu", ["Landing Page", "Login/Signup", "Tutor Bot", "Study Material Bot"],
        icons=["house", "person", "chat-dots", "file-earmark-text"],
        menu_icon="cast", default_index=0
    )

if selected == "Landing Page":
    st.title("EduMate — AI-Powered Personal Learning Assistant")
    st.write("""
    Upload your textbooks, lecture notes, and PDFs — then ask EduBot to explain topics, summarize chapters, 
    or generate short quizzes and practice questions from your own materials.
    """)
    st.write("Use the sidebar to login, upload materials, and chat with EduBot.")

if selected == "Login/Signup":
    st.header("Login/ Signup")

    if "user_id" in st.session_state:
        st.info(f"You are logged in as {st.session_state['first_name']} {st.session_state['last_name']}")
        if st.button("Logout"):
            st.session_state.clear()
            st.success("Logged Out Successfully!")

    else:
        action = st.selectbox("Select an action", ['Login', 'Sign Up'])

        if action == "Sign Up":
            st.subheader("Sign Up")
            with st.form("signup_form"):
                first_name = st.text_input("First Name")
                last_name = st.text_input("Last Name")
                dob = st.date_input("Date Of Birth")
                email = st.text_input("Email")
                password = st.text_input("Password", type='password')
                submitted = st.form_submit_button("Sign Up")
                
                if submitted:
                    success, msg = sign_up(first_name, last_name, dob, email, password)
                    if success:
                        st.success(msg)
                    else:
                        st.error(msg)
        
        elif action == "Login":
            st.subheader("Login")
            with st.form("login_form"):
                email = st.text_input("Email")
                password = st.text_input("Password", type='password')
                submitted = st.form_submit_button("Login")
                
                if submitted:
                    if not all([email, password]):
                        st.error("Please enter both email and password.")
                    else:
                        user = login(email, password)
                        if user:
                            st.session_state['user_id'], st.session_state['first_name'], st.session_state['last_name'] = user
                            st.success(f"Logged in as: {user[1]} {user[2]}!")
                            st.session_state.messages[st.session_state['user_id']] = []
                        else:
                            st.error("Invalid Email or Password")


if selected == "Tutor Bot":
    st.subheader("Chat with EduBot")
    if 'user_id' not in st.session_state:
        st.warning("Please login to access the EduBot")
    else:
        st.info(f"Welcome {st.session_state['first_name']} !!")
        st.write("Ask your questions and get insights on concepts and explanations.")
        
        chat_history = st.session_state.messages.get(st.session_state['user_id'], [])

        chat_bot = model.start_chat(
            history=[
                {'role': 'user' if msg['role'] == 'user' else 'model', 'parts': [msg['parts']]} for msg in chat_history
            ]
        )

        for message in chat_history:
            if message['role'] == 'user':
                st.chat_message(message['role']).markdown(message['parts'])
            else:
                st.chat_message(message['role']).markdown(message['parts'])

        user_question = st.chat_input("Type your question here: ")

        if user_question:
            if any(word in user_question.lower() for word in ['abuse', 'offensive', 'inappropriate']):
                st.error("The input contains inappropriate content. Please keep the conversation related to education and learning.")
            else:
                st.chat_message("user").markdown(user_question)
                chat_history.append(
                    {'role': 'user', 'parts': user_question}
                )

                with st.spinner("Thinking..."):
                        response = chat_bot.send_message(user_question)
                        st.chat_message("assistant").markdown(response.text)
                        chat_history.append(
                            {'role': 'assistant', 'parts': response.text}
                        )
                

                st.session_state.messages[st.session_state['user_id']] = chat_history


if selected == "Study Material Bot":
    st.subheader("Study Material Reader")
    if 'user_id' not in st.session_state:
        st.warning("Please login to access the Study Material Bot")
    else:
        st.info(f"Welcome {st.session_state['first_name']} !!")
        
        choice = None
        with st.expander("Select the feature", expanded=True):
            choice = st.radio(
                "Choose an action",
                options=["Upload Study Material", "View File Parts", "Chat with Study Material Bot"],
                key=f"radio_{st.session_state['user_id']}"
            )
        
        if choice == "Upload Study Material":
            st.subheader("Upload Study Material")
            file = st.file_uploader(
                "Upload your study material (PDF)",
                type='pdf',
                key=f"upload_{st.session_state['user_id']}"
            )
            if file:
                file_name = file.name
                try:
                    if not os.path.exists(UPLOAD_DIR):
                        os.makedirs(UPLOAD_DIR, exist_ok=True)
                    
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
                        tmp_file.write(file.read())
                        tmp_file_path = tmp_file.name
                    
                    file_path = os.path.join(UPLOAD_DIR, f"{st.session_state['user_id']}_{file_name}")
                    
                    if st.button("Save file", key=f"save_{st.session_state['user_id']}_{file_name}"):
                        try:
                            os.replace(tmp_file_path, file_path)
                            save_file(st.session_state['user_id'], file_name, file_path)
                            st.success(f"File {file_name} saved successfully!")
                        except Exception as e:
                            st.error(f"Error saving file: {str(e)}")
                            if os.path.exists(tmp_file_path):
                                os.remove(tmp_file_path)
                except Exception as e:
                    st.error(f"Error processing upload: {str(e)}")
            
            st.subheader("Your Uploaded Files")
            files = get_user_files(st.session_state['user_id'])
            if files:
                for fname, fpath in files:
                    st.markdown(f"- {fname}")
                    if st.button(f"Delete {fname}", key=f"del_{fname}"):
                        try:
                            delete_file(st.session_state['user_id'], fname)
                            if os.path.exists(fpath):
                                os.remove(fpath)
                            st.success(f"File {fname} deleted successfully!")
                        except Exception as e:
                            st.error(f"Error deleting file: {str(e)}")
            else:
                st.info("No files uploaded yet.")
        
        elif choice == "View File Parts":
            files = get_user_files(st.session_state['user_id'])
            if not files:
                st.warning("Please upload at least one study material first.")
            else:
                s_file = st.selectbox(
                    "Select the file to view",
                    options=[fname for fname, _ in files],
                    key=f"select_view_{st.session_state['user_id']}"
                )
                if s_file:
                    file_path = next(fpath for fname, fpath in files if fname == s_file)
                    if st.button("View Parts", key=f"view_{s_file}"):
                        try:
                            with st.spinner("Extracting Parts..."):
                                pdf_reader = PdfReader(file_path)
                                text = ''
                                for page in pdf_reader.pages:
                                    page_text = page.extract_text()
                                    if page_text:
                                        text += page_text
                                if text:
                                    st.subheader(f"Parts of {s_file}")
                                    st.write(text)
                                else:
                                    st.error("No extractable text found in the PDF.")
                        except Exception as e:
                            st.error(f"Error reading file: {str(e)}")
                            
        elif choice == "Chat with Study Material Bot":
            files = get_user_files(st.session_state['user_id'])
            if not files:
                st.warning("Please upload at least one study material first.")
            else:
                s_file = st.selectbox(
                    "Select the file to chat with",
                    options=[fname for fname, _ in files],
                    key=f"select_chat_{st.session_state['user_id']}"
                )
                file_path = next(fpath for fname, fpath in files if fname == s_file)
                if file_path and os.path.exists(file_path):
                    try:
                        pdf_reader = PdfReader(file_path)
                        text = ''
                        for page in pdf_reader.pages:
                            page_text = page.extract_text()
                            if page_text:
                                text += page_text
                        if not text or not isinstance(text, str):
                            st.error("Failed to extract valid text from the PDF. Please ensure the PDF contains readable text.")
                        else:
                            chunks = get_chunks(text)
                            db = get_vector_store(chunks)
                            
                            if st.session_state.get('messages') is None:
                                st.session_state['messages'] = {}
                            chat_history = st.session_state['messages'].get(st.session_state['user_id'], [])
                            for message in chat_history:
                                st.chat_message(message['role']).markdown(message['parts'])
                            
                            user_question = st.chat_input("Ask a question about this material...")
                            if user_question:
                                if any(word in user_question.lower() for word in ['abuse', 'offensive', 'inappropriate']):
                                    st.error("The input contains inappropriate content. Please keep the conversation related to education and learning.")
                                else:
                                    st.chat_message("user").markdown(user_question)
                                    chat_history.append({'role': 'user', 'parts': user_question})
                                    with st.spinner("Analyzing material..."):
                                        try:
                                            rel_text = get_rel_text(user_question, db)
                                            response_text = bot_response(model, user_question, [rel_text], chat_history)
                                            st.chat_message("assistant").markdown(response_text)
                                            chat_history.append({'role': 'assistant', 'parts': response_text})
                                        except Exception as e:
                                            st.error(f"Error generating response: {str(e)}")
                                    st.session_state['messages'][st.session_state['user_id']] = chat_history
                    except Exception as e:
                        st.error(f"Error processing material: {str(e)}")
                else:
                    st.error("Selected file not found. Please re-upload it.")