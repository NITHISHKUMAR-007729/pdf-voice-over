from pypdf import PdfReader
from gtts import gTTS
import re
import os
import sys

def robust_pdf_reading(pdf_path):
    """Handle PDF reading with better error handling using pypdf"""
    try:
        # Check if file exists
        if not os.path.exists(pdf_path):
            print(f"Error: File not found at {pdf_path}")
            return None
            
        # Use file path directly with PdfReader
        reader = PdfReader(pdf_path)
        
        # Check if PDF is encrypted
        if reader.is_encrypted:
            print("PDF is encrypted. Trying to decrypt...")
            # Try empty password first
            if reader.decrypt(''):
                print("Successfully decrypted with empty password")
            else:
                print("Could not decrypt PDF - password required")
                return None
        
        return reader
        
    except Exception as e:
        print(f"Error reading PDF: {e}")
        return None

def enhanced_clean(text):
    """Clean extracted text for better TTS output"""
    if not text:
        return ""
    
    # Remove page numbers and headers/footers
    text = re.sub(r'\bPage\s*\d+\b', '', text)
    text = re.sub(r'\b\d+\s+of\s+\d+\b', '', text)
    
    # Fix common PDF extraction issues
    text = re.sub(r'(\w+)-\s*\n\s*(\w+)', r'\1\2', text)  # Handle hyphenated words
    text = re.sub(r'\s+', ' ', text)  # Normalize whitespace
    
    # Add proper sentence separation
    text = re.sub(r'([.!?])\s*', r'\1\n', text)
    
    # Remove multiple newlines
    text = re.sub(r'\n+', '\n', text)
    
    # Remove special characters that might affect speech
    text = re.sub(r'[^\w\s.,!?;:\n\-]', ' ', text)
    
    return text.strip()

def split_text_for_tts(text, max_chars=4000):
    """
    Split text into chunks for gTTS (Google TTS has ~5000 char limit)
    """
    if not text:
        return []
        
    if len(text) <= max_chars:
        return [text]
    
    chunks = []
    current_chunk = ""
    
    # Split by paragraphs first
    paragraphs = text.split('\n\n')
    
    for paragraph in paragraphs:
        # If paragraph is too long, split by sentences
        if len(paragraph) > max_chars:
            sentences = re.split(r'([.!?]+\s*)', paragraph)
            temp_chunk = ""
            
            for i in range(0, len(sentences), 2):
                if i < len(sentences):
                    if i + 1 < len(sentences):
                        sentence = sentences[i] + sentences[i+1]
                    else:
                        sentence = sentences[i]
                    
                    if len(temp_chunk) + len(sentence) <= max_chars:
                        temp_chunk += sentence
                    else:
                        if temp_chunk:
                            chunks.append(temp_chunk.strip())
                        temp_chunk = sentence
            
            if temp_chunk:
                chunks.append(temp_chunk.strip())
        else:
            # If current chunk + paragraph is too big, start new chunk
            if len(current_chunk) + len(paragraph) <= max_chars:
                if current_chunk:
                    current_chunk += '\n\n' + paragraph
                else:
                    current_chunk = paragraph
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = paragraph
    
    if current_chunk:
        chunks.append(current_chunk.strip())
    
    return chunks

def play_audio_file(file_path):
    """Play audio file based on operating system"""
    try:
        if os.name == 'nt':  # Windows
            os.system(f'start "" "{file_path}"')
        elif sys.platform == 'darwin':  # macOS
            os.system(f'afplay "{file_path}"')
        else:  # Linux
            os.system(f'xdg-open "{file_path}"')
        return True
    except Exception as e:
        print(f"Error playing audio file: {e}")
        return False

def pdf_to_speech(pdf_path, output_file="java_questions.mp3", language='en', tld='co.in'):
    """
    Main function to convert PDF to speech
    """
    print("Starting PDF to Speech conversion...")
    
    # Read PDF
    reader = robust_pdf_reading(pdf_path)
    if not reader:
        print("Failed to read PDF. Exiting.")
        return False
    
    try:
        num_pages = len(reader.pages)
        print(f"Total pages in PDF: {num_pages}")
        
        # Extract text from all pages
        text = ""
        for i in range(num_pages):
            try:
                page = reader.pages[i]
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n\n"  # Add double newline between pages
                    print(f"✓ Processed page {i+1}/{num_pages}")
                else:
                    print(f"⚠ No text found on page {i+1}/{num_pages}")
            except Exception as e:
                print(f"✗ Error extracting text from page {i+1}: {e}")
        
        if not text.strip():
            print("No text could be extracted from the PDF")
            return False
        
        print(f"Raw text extracted: {len(text)} characters")
        
        # Clean the text
        cleaned_text = enhanced_clean(text)
        print(f"Cleaned text length: {len(cleaned_text)} characters")
        
        if not cleaned_text:
            print("No text remaining after cleaning")
            return False
        
        # Split text into chunks if necessary
        text_chunks = split_text_for_tts(cleaned_text)
        print(f"Text split into {len(text_chunks)} chunk(s)")
        
        # Convert text to speech
        if len(text_chunks) == 1:
            # Single chunk - simple conversion
            print("Converting text to speech...")
            tts = gTTS(text=text_chunks[0], lang=language, tld=tld, slow=False)
            tts.save(output_file)
            print(f"✓ Audio saved as: {output_file}")
        else:
            # Multiple chunks - create multiple files
            print("Converting multiple text chunks to speech...")
            
            for i, chunk in enumerate(text_chunks):
                print(f"Processing chunk {i+1}/{len(text_chunks)} ({len(chunk)} chars)...")
                
                if i == 0:
                    # Save first chunk as main file
                    output_path = output_file
                else:
                    # Save additional chunks with numbered names
                    name, ext = os.path.splitext(output_file)
                    output_path = f"{name}_part_{i+1}{ext}"
                
                tts = gTTS(text=chunk, lang=language, tld=tld, slow=False)
                tts.save(output_path)
                print(f"✓ Saved: {output_path}")
        
        # Play the main audio file
        print("Playing audio file...")
        if play_audio_file(output_file):
            print("✓ Audio playback started!")
        else:
            print("⚠ Audio file saved but could not be played automatically")
        
        return True
        
    except Exception as e:
        print(f"✗ Error processing PDF: {e}")
        return False

def main():
    """Main execution function"""
    # Update this path to your actual PDF file location
    pdf_path = r'C:\Users\DELL\OneDrive\Desktop\project 2\Java Basic 20 Q with A.pdf'
    
    # Validate path
    if not os.path.exists(pdf_path):
        print(f"Error: The file '{pdf_path}' does not exist.")
        print("Please check the path and try again.")
        
        # Show current directory files to help debug
        current_dir = os.path.dirname(pdf_path) or '.'
        print(f"\nPDF files in directory '{current_dir}':")
        try:
            files = os.listdir(current_dir)
            pdf_files = [f for f in files if f.lower().endswith('.pdf')]
            if pdf_files:
                for file in pdf_files:
                    print(f"  - {file}")
            else:
                print("  No PDF files found")
        except Exception as e:
            print(f"  Could not list directory: {e}")
        return
    
    # Output file name
    output_file = "java_questions_audio.mp3"
    
    print(f"Processing PDF: {os.path.basename(pdf_path)}")
    print(f"Output will be saved as: {output_file}")
    print("-" * 50)
    
    # Convert PDF to speech
    success = pdf_to_speech(pdf_path, output_file)
    
    if success:
        print("\n" + "="*50)
        print("🎉 PDF to Speech conversion completed successfully!")
        print(f"📁 Audio file: {output_file}")
        print("="*50)
        
        # Show file size
        if os.path.exists(output_file):
            file_size = os.path.getsize(output_file) / (1024 * 1024)  # MB
            print(f"📊 File size: {file_size:.2f} MB")
    else:
        print("\n❌ PDF to Speech conversion failed.")

# Alternative: Try with PyPDF2 if pypdf doesn't work
def try_with_pypdf2(pdf_path, output_file="output_pypdf2.mp3"):
    """Alternative method using PyPDF2 with proper file handling"""
    try:
        import PyPDF2
        print("Trying with PyPDF2...")
        
        with open(pdf_path, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            num_pages = len(reader.pages)
            
            text = ""
            for i in range(num_pages):
                page_text = reader.pages[i].extract_text()
                if page_text:
                    text += page_text + " "
            
            if text:
                # Basic cleaning
                text = re.sub(r'\s+', ' ', text).strip()
                print(f"Extracted {len(text)} characters with PyPDF2")
                
                tts = gTTS(text=text, lang='en', tld='co.in', slow=False)
                tts.save(output_file)
                print(f"Audio saved as: {output_file}")
                os.system(f'start "" "{output_file}"')
                return True
        
        return False
        
    except Exception as e:
        print(f"PyPDF2 also failed: {e}")
        return False

if __name__ == "__main__":
    # First install required package if not already installed
    try:
        from pypdf import PdfReader
    except ImportError:
        print("Installing required package: pypdf")
        os.system("pip install pypdf")
        from pypdf import PdfReader
    
    try:
        from gtts import gTTS
    except ImportError:
        print("Installing required package: gtts")
        os.system("pip install gtts")
        from gtts import gTTS
    
    # Run the main function
    main()
    
    # If main fails, uncomment the line below to try PyPDF2 as fallback
    # try_with_pypdf2(r'C:\Users\DELL\OneDrive\Desktop\project 2\Java Basic 20 Q with A.pdf')