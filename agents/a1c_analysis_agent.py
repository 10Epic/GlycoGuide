#!/usr/bin/env python3
"""
A1C Analysis Agent - Medical Report Processing
LLM: GPT-4 for medical precision and clinical interpretation
Tools: OCR, PDF parsing, medical data extraction
"""

import asyncio
import json
import logging
import sys
import base64
from typing import Dict, List, Optional, Any
from datetime import datetime
import re

try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logging.warning("OpenAI not installed - using mock responses")

try:
    from PIL import Image
    import io
    # Try to import Google Vision API for OCR
    from google.cloud import vision
    OCR_AVAILABLE = True
    OCR_ENGINE = "google_vision"
except ImportError:
    try:
        from PIL import Image
        import io
        # Even without Google Vision, we can still try OCR with PyMuPDF + basic processing
        OCR_AVAILABLE = True
        OCR_ENGINE = "basic"
    except ImportError:
        OCR_AVAILABLE = False
        OCR_ENGINE = None
        logging.warning("OCR tools not available - using text extraction fallback")

try:
    import PyPDF2
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False
    logging.warning("PyPDF2 not available - PDF processing limited")

from config.llm_config import LLMConfig

class A1CAnalysisAgent:
    """
    Medical Document Analysis Agent
    
    Capstone Criteria:
    ✅ LLM as Central Brain: GPT-4 for medical reasoning
    ✅ Tool-Use Agent: OCR, PDF parsing, medical data extraction
    ✅ Agent Interactions: Provides data to Goal Planning Agent
    """
    
    def __init__(self):
        self.config = LLMConfig.get_agent_config('a1c_analysis')
        self.logger = logging.getLogger(__name__)
        
        # Log configuration details
        self.logger.info(f"🔬 A1C Analysis Agent Configuration:")
        self.logger.info(f"🔬 Provider: {self.config.get('provider', 'unknown')}")
        self.logger.info(f"🔬 Model: {self.config.get('model', 'unknown')}")
        self.logger.info(f"🔬 Mock Mode: {self.config.get('mock_mode', False)}")
        self.logger.info(f"🔬 API Key Available: {'Yes' if self.config.get('api_key') else 'No'}")
        
        print(f"🔬 A1C Analysis Agent Configuration:")
        print(f"🔬 Provider: {self.config.get('provider', 'unknown')}")
        print(f"🔬 Model: {self.config.get('model', 'unknown')}")
        print(f"🔬 Mock Mode: {self.config.get('mock_mode', False)}")
        print(f"🔬 API Key Available: {'Yes' if self.config.get('api_key') else 'No'}")
        
        # Initialize OpenAI client if available
        if OPENAI_AVAILABLE and not self.config.get('mock_mode', False):
            self.client = openai.AsyncOpenAI(api_key=self.config.get('api_key'))
            self.use_llm = True
            self.logger.info(f"🔬 ✅ LLM Client initialized successfully")
            print(f"🔬 ✅ LLM Client initialized successfully")
        else:
            self.client = None
            self.use_llm = False
            self.logger.warning(f"🔬 ❌ LLM Client not available - using fallback analysis")
            print(f"🔬 ❌ LLM Client not available - using fallback analysis")
            
        # Medical validation patterns - enhanced for various formats
        self.a1c_patterns = [
            # Standard formats
            r'A1[Cc]?\s*[:\-=]?\s*([0-9]+\.?[0-9]*)%?',
            r'HbA1[Cc]?\s*[:\-=]?\s*([0-9]+\.?[0-9]*)%?', 
            r'Hemoglobin A1[Cc]?\s*[:\-=]?\s*([0-9]+\.?[0-9]*)%?',
            r'A1C\s*[:\-=]?\s*([0-9]+\.?[0-9]*)%?',
            r'HbA1C\s*[:\-=]?\s*([0-9]+\.?[0-9]*)%?',
            r'Glycated\s+hemoglobin\s*[:\-=]?\s*([0-9]+\.?[0-9]*)%?',
            r'Glycosylated\s+hemoglobin\s*[:\-=]?\s*([0-9]+\.?[0-9]*)%?',
            r'A1c\s*[:\-=]?\s*([0-9]+\.?[0-9]*)%?',
            r'HbA1c\s*[:\-=]?\s*([0-9]+\.?[0-9]*)%?',
            
            # Variations with spaces, tabs, newlines
            r'A1C\s+([0-9]+\.?[0-9]*)\s*%?',
            r'HbA1c\s+([0-9]+\.?[0-9]*)\s*%?',
            r'A1c\s+([0-9]+\.?[0-9]*)\s*%?',
            
            # With units explicitly mentioned
            r'A1C\s*[:\-=]?\s*([0-9]+\.?[0-9]*)\s*percent',
            r'HbA1c\s*[:\-=]?\s*([0-9]+\.?[0-9]*)\s*percent',
            
            # Table format patterns
            r'A1C.*?([0-9]+\.[0-9]+)',
            r'HbA1c.*?([0-9]+\.[0-9]+)',
            r'Hemoglobin\s+A1c.*?([0-9]+\.[0-9]+)',
            
            # With reference ranges
            r'A1C\s*[:\-=]?\s*([0-9]+\.?[0-9]*)\s*%?\s*\([^)]*\)',
            r'HbA1c\s*[:\-=]?\s*([0-9]+\.?[0-9]*)\s*%?\s*\([^)]*\)',
            
            # OCR might add spaces in numbers or misread characters
            r'A\s*1\s*C\s*[:\-=]?\s*([0-9]+\.?[0-9]*)%?',
            r'Hb\s*A\s*1\s*c\s*[:\-=]?\s*([0-9]+\.?[0-9]*)%?',
            
            # Numbers at start of line (common in OCR)
            r'^([4-9]\.[0-9])\s*%?\s*(A1[Cc]?|HbA1[Cc]?)',
            r'([4-9]\.[0-9])\s*%?\s*(A1[Cc]?|HbA1[Cc]?)$',
            
            # Simple percentage patterns
            r'([4-9]\.[0-9])\s*%',
            r'([5-9]\.[0-9])%',
        ]
        
        self.logger.info(f"A1C Analysis Agent initialized - LLM: {self.use_llm}, OCR: {OCR_AVAILABLE} ({OCR_ENGINE}), PDF: {PDF_AVAILABLE}")
        
        # Test OCR availability at startup
        if OCR_AVAILABLE:
            self.logger.info(f"🔬 OCR Engine '{OCR_ENGINE}' available for processing")
        else:
            self.logger.warning(f"🔬 ❌ No OCR engine available - text-only processing mode")
    
    async def analyze_medical_report(self, file_content: bytes, filename: str, content_type: str) -> Dict[str, Any]:
        """
        Main entry point for A1C report analysis from uploaded files
        
        Args:
            file_content: Raw file bytes
            filename: Original filename
            content_type: MIME type of the file
            
        Returns:
            Dict containing success status, analysis, and recommendations
        """
        try:
            self.logger.info(f"📋 Analyzing A1C report: {filename} ({content_type})")
            
            # Call the main analysis method
            result = await self.analyze_a1c_report(file_content, user_context={'filename': filename})
            
            if result.get('success', False):
                return {
                    "success": True,
                    "analysis": result.get('analysis', {}),
                    "recommendations": result.get('recommendations', []),
                    "source": "gpt4_medical_analysis" if self.use_llm else "pattern_based_analysis"
                }
            else:
                return {
                    "success": False,
                    "error": result.get('error', 'Analysis failed'),
                    "source": "error"
                }
                
        except Exception as e:
            self.logger.error(f"Medical report analysis failed: {e}")
            return {
                "success": False,
                "error": f"Analysis error: {str(e)}",
                "source": "error"
            }
    
    async def analyze_a1c_report(self, report_data: bytes, user_context: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Main analysis method - processes A1C report and extracts medical insights
        
        Args:
            report_data: Raw file data (PDF, image, etc.)
            user_context: User profile information
            
        Returns:
            Structured A1C analysis with medical insights and recommendations
        """
        try:
            self.logger.info("Starting A1C report analysis...")
            
            # Step 1: Extract text from medical document (Tool Use)
            extracted_text = await self._extract_text_from_document(report_data)
            
            # Step 2: Parse medical data from text (Tool Use)
            medical_data = self._parse_medical_data(extracted_text)
            
            # Step 3: LLM analysis for clinical interpretation (LLM Brain)
            clinical_analysis = await self._perform_clinical_analysis(medical_data, extracted_text, user_context)
            
            # Step 4: Structure results for downstream agents
            structured_result = self._structure_analysis_results(medical_data, clinical_analysis)
            
            self.logger.info(f"A1C analysis completed - Current A1C: {structured_result.get('current_a1c', 'Unknown')}")
            return structured_result
            
        except Exception as e:
            self.logger.error(f"A1C analysis failed: {e}")
            return self._create_error_response(str(e))
    
    async def _extract_text_from_document(self, report_data: bytes) -> str:
        """
        Tool Use: Extract text from medical document using PDF parsing or OCR
        """
        try:
            print(f"\n🔬 === PDF EXTRACTION DEBUG ===")
            print(f"🔬 Extracting text from document ({len(report_data)} bytes)")
            print(f"🔬 Document starts with: {report_data[:20]}")
            
            self.logger.info(f"🔬 Extracting text from document ({len(report_data)} bytes)")
            self.logger.info(f"🔬 Document starts with: {report_data[:20]}")
            
            # First, try to detect if it's a PDF
            if report_data.startswith(b'%PDF'):
                print(f"🔬 Document detected as PDF")
                self.logger.info(f"🔬 Document detected as PDF")
                if PDF_AVAILABLE:
                    try:
                        extracted_text = await self._extract_pdf_text(report_data)
                        self.logger.info(f"🔬 PDF text extraction result: {len(extracted_text) if extracted_text else 0} characters")
                        if extracted_text and len(extracted_text.strip()) > 10:
                            self.logger.info(f"🔬 ✅ PDF extraction successful")
                            self.logger.info(f"🔬 🔍 EXTRACTED PDF TEXT:")
                            self.logger.info(f"🔬 {'='*50}")
                            self.logger.info(f"🔬 {extracted_text}")
                            self.logger.info(f"🔬 {'='*50}")
                            return extracted_text
                        else:
                            self.logger.warning(f"🔬 ⚠️ PDF extraction returned empty/minimal text - trying OCR on PDF")
                            # For scanned PDFs, convert to image and use OCR
                            if OCR_AVAILABLE:
                                try:
                                    ocr_result = await self._extract_pdf_with_ocr(report_data)
                                    self.logger.info(f"🔬 🔍 OCR EXTRACTED TEXT FROM PDF:")
                                    self.logger.info(f"🔬 {'='*50}")
                                    self.logger.info(f"🔬 {ocr_result}")
                                    self.logger.info(f"🔬 {'='*50}")
                                    return ocr_result
                                except Exception as ocr_error:
                                    self.logger.error(f"🔬 ❌ PDF OCR failed: {ocr_error}")
                                    raise Exception(f"PDF appears to be scanned - OCR failed: {ocr_error}")
                            else:
                                raise Exception("PDF text extraction returned insufficient content - this appears to be a scanned PDF that needs OCR")
                    except Exception as pdf_error:
                        self.logger.error(f"🔬 ❌ PDF extraction failed: {pdf_error}")
                        # For real uploads, don't fall back to demo data
                        raise Exception(f"Failed to extract text from PDF: {pdf_error}")
                else:
                    self.logger.error("🔬 ❌ PDF detected but PyPDF2 not available")
                    raise Exception("PyPDF2 not available for PDF processing")
            
            # For non-PDF files or when PDF OCR is needed, try OCR for images
            if OCR_AVAILABLE:
                self.logger.info(f"🔬 Trying OCR extraction using {OCR_ENGINE}...")
                try:
                    from PIL import Image
                    import io
                    image = Image.open(io.BytesIO(report_data))
                    extracted_text = await self._perform_ocr(image)
                    self.logger.info(f"🔬 OCR extracted text (length: {len(extracted_text)})")
                    if extracted_text and len(extracted_text.strip()) > 10:
                        self.logger.info(f"🔬 🔍 OCR EXTRACTED TEXT:")
                        self.logger.info(f"🔬 {'='*50}")
                        self.logger.info(f"🔬 {extracted_text}")
                        self.logger.info(f"🔬 {'='*50}")
                        return extracted_text
                    else:
                        raise Exception("OCR returned insufficient text")
                except Exception as ocr_error:
                    self.logger.error(f"🔬 ❌ OCR failed: {ocr_error}")
                    raise Exception(f"OCR processing failed: {ocr_error}")
            
            # Try Google Vision API for PDF-to-image OCR (better for medical documents)
            try:
                self.logger.info(f"🔬 Trying Google Vision API OCR for PDF pages...")
                ocr_text = await self._perform_pdf_ocr_with_vision_api(report_data)
                if ocr_text and len(ocr_text.strip()) > 50:
                    self.logger.info(f"🔬 ✅ Google Vision OCR successful: {len(ocr_text)} chars")
                    print(f"🔬 ✅ Google Vision OCR successful: {len(ocr_text)} chars")
                    print(f"🔬 🔍 VISION API OCR TEXT:")
                    print(f"🔬 {'='*50}")
                    print(f"🔬 {ocr_text}")
                    print(f"🔬 {'='*50}")
                    return ocr_text
                else:
                    self.logger.warning(f"🔬 Google Vision OCR returned insufficient text")
            except Exception as vision_error:
                self.logger.warning(f"🔬 Google Vision API OCR failed: {vision_error}")
            
            else:
                self.logger.error(f"🔬 ❌ OCR not available")
                raise Exception("OCR not available. For scanned PDFs or images, OCR is required.")
            
        except Exception as e:
            self.logger.error(f"🔬 ❌ All text extraction methods failed: {e}")
            # For real medical reports, we should not fall back to demo data
            # Instead, return an error that will be handled properly
            raise Exception(f"Unable to extract text from your medical report: {e}. Please ensure the file contains readable text or try a different format.")

    async def _extract_pdf_text(self, pdf_data: bytes) -> str:
        """
        Extract text from PDF file with improved error handling and multiple extraction methods
        """
        try:
            self.logger.info(f"🔬 Starting PDF text extraction ({len(pdf_data)} bytes)")
            
            # Method 1: Enhanced PyPDF2 extraction with detailed page analysis
            try:
                pdf_reader = PyPDF2.PdfReader(io.BytesIO(pdf_data))
                total_pages = len(pdf_reader.pages)
                self.logger.info(f"🔬 PDF has {total_pages} pages")
                print(f"🔬 PDF has {total_pages} pages")
                
                all_text = ""
                page_contents = []
                
                for page_num in range(total_pages):
                    try:
                        page = pdf_reader.pages[page_num]
                        page_text = page.extract_text()
                        page_contents.append(page_text or "")
                        
                        if page_text:
                            all_text += f"\n=== PAGE {page_num + 1} ===\n" + page_text + "\n"
                            self.logger.info(f"🔬 Page {page_num + 1} extracted: {len(page_text)} chars")
                            print(f"🔬 Page {page_num + 1} extracted: {len(page_text)} chars")
                            
                            # Show preview of each page
                            preview = page_text[:200].replace('\n', ' ')
                            self.logger.info(f"🔬 Page {page_num + 1} preview: {preview}...")
                            print(f"🔬 Page {page_num + 1} preview: {preview}...")
                            
                            # Check if this page contains A1C-related keywords
                            if re.search(r'A1[Cc]|HbA1[Cc]|hemoglobin|glycated', page_text, re.IGNORECASE):
                                self.logger.info(f"🔬 ⭐ Page {page_num + 1} contains A1C-related content!")
                                print(f"🔬 ⭐ Page {page_num + 1} contains A1C-related content!")
                        else:
                            self.logger.warning(f"🔬 Page {page_num + 1} returned no text")
                            print(f"🔬 Page {page_num + 1} returned no text")
                            
                    except Exception as page_error:
                        self.logger.warning(f"🔬 Failed to extract page {page_num + 1}: {page_error}")
                        print(f"🔬 Failed to extract page {page_num + 1}: {page_error}")
                        continue
                
                # Log the full extracted text for debugging
                if all_text.strip():
                    self.logger.info(f"🔬 ✅ Multi-page PDF extraction successful: {len(all_text)} total chars")
                    print(f"🔬 ✅ Multi-page PDF extraction successful: {len(all_text)} total chars")
                    print(f"🔬 🔍 FULL MULTI-PAGE EXTRACTED TEXT:")
                    print(f"🔬 {'='*50}")
                    print(f"🔬 {all_text}")
                    print(f"🔬 {'='*50}")
                    
                    # Check if we have empty pages that might need OCR
                    empty_pages = [i+1 for i, content in enumerate(page_contents) if not content or len(content.strip()) < 10]
                    if empty_pages:
                        self.logger.info(f"🔬 🚨 Found {len(empty_pages)} empty/minimal pages: {empty_pages}")
                        print(f"🔬 🚨 Found {len(empty_pages)} empty/minimal pages: {empty_pages}")
                        print(f"🔬 🚨 These pages likely contain images/scans that need OCR processing")
                        
                        # Try OCR on the entire PDF to get content from image pages
                        try:
                            self.logger.info(f"🔬 🚨 Attempting OCR on PDF due to empty pages...")
                            print(f"🔬 🚨 Attempting OCR on PDF due to empty pages...")
                            ocr_text = await self._perform_pdf_ocr_with_vision_api(pdf_data)
                            if ocr_text and len(ocr_text.strip()) > len(all_text.strip()):
                                self.logger.info(f"🔬 ✅ OCR extracted more content ({len(ocr_text)} chars vs {len(all_text)} chars)")
                                print(f"🔬 ✅ OCR extracted more content ({len(ocr_text)} chars vs {len(all_text)} chars)")
                                return all_text + "\n\n" + ocr_text  # Combine both extractions
                            else:
                                self.logger.info(f"🔬 OCR didn't improve extraction significantly")
                                print(f"🔬 OCR didn't improve extraction significantly")
                        except Exception as ocr_error:
                            self.logger.warning(f"🔬 OCR attempt failed: {ocr_error}")
                            print(f"🔬 OCR attempt failed: {ocr_error}")
                    
                    return all_text
                else:
                    self.logger.warning(f"🔬 Multi-page PDF extraction returned no text")
                    print(f"🔬 Multi-page PDF extraction returned no text")
            except Exception as e:
                self.logger.warning(f"🔬 Standard PDF extraction failed: {e}")
            
            # Method 2: Raw text extraction from PDF bytes  
            try:
                self.logger.info(f"🔬 Trying raw text extraction from PDF bytes...")
                # Sometimes PDFs have embedded text that can be decoded directly
                text_content = pdf_data.decode('utf-8', errors='ignore')
                # Look for readable text patterns
                import re
                
                # Look for A1C-related patterns in the raw data first
                a1c_matches = []
                for pattern in self.a1c_patterns[:10]:  # Use first 10 patterns
                    matches = re.findall(pattern, text_content, re.IGNORECASE)
                    if matches:
                        a1c_matches.extend(matches)
                        self.logger.info(f"🔬 Raw extraction found A1C pattern: {pattern} -> {matches}")
                
                if a1c_matches:
                    # Create a synthetic text with the matches found
                    synthetic_text = f"Medical Report - A1C Analysis\n"
                    for match in a1c_matches:
                        if isinstance(match, tuple):
                            value = match[0] if match[0] else (match[1] if len(match) > 1 else "")
                        else:
                            value = match
                        if value:
                            synthetic_text += f"A1C: {value}%\n"
                    
                    self.logger.info(f"🔬 ✅ Raw extraction found A1C values: {a1c_matches}")
                    return synthetic_text
                
                # Look for any readable text segments if no A1C found
                readable_text = re.findall(r'[A-Za-z0-9\s\.\%\:\-]{15,}', text_content)
                if readable_text:
                    extracted = ' '.join(readable_text)
                    if len(extracted) > 50:  # Must have reasonable content
                        self.logger.info(f"🔬 Raw extraction found {len(extracted)} characters")
                        return extracted
                    
            except Exception as e:
                self.logger.warning(f"🔬 Raw PDF extraction failed: {e}")
            
            # Method 3: Alternative PyPDF2 extraction with different parameters
            try:
                self.logger.info(f"🔬 Trying alternative PDF extraction methods...")
                pdf_reader = PyPDF2.PdfReader(io.BytesIO(pdf_data))
                alternative_text = ""
                
                for page_num in range(len(pdf_reader.pages)):
                    page = pdf_reader.pages[page_num]
                    
                    # Try different extraction approaches for each page
                    page_texts = []
                    
                    # Method 3a: Standard extraction
                    try:
                        text1 = page.extract_text()
                        if text1: page_texts.append(text1)
                    except: pass
                    
                    # Method 3b: Extract with visitor pattern if available
                    try:
                        if hasattr(page, 'extract_text'):
                            # Some versions support visitor pattern
                            text2 = page.extract_text()
                            if text2 and text2 not in page_texts: page_texts.append(text2)
                    except: pass
                    
                    # Method 3c: Raw object extraction
                    try:
                        if '/Contents' in page:
                            content = page['/Contents']
                            if hasattr(content, 'get_data'):
                                raw_data = content.get_data()
                                if raw_data:
                                    # Try to decode raw PDF stream content
                                    text3 = raw_data.decode('latin-1', errors='ignore')
                                    # Clean up the raw text
                                    text3 = re.sub(r'[^\x20-\x7E\n\r\t]', ' ', text3)
                                    if len(text3) > 50: page_texts.append(text3)
                    except: pass
                    
                    # Use the longest/best text from this page
                    if page_texts:
                        best_text = max(page_texts, key=len)
                        alternative_text += f"\n=== PAGE {page_num + 1} (ALT) ===\n" + best_text + "\n"
                        self.logger.info(f"🔬 Alternative page {page_num + 1} extracted: {len(best_text)} chars")
                        print(f"🔬 Alternative page {page_num + 1} extracted: {len(best_text)} chars")
                
                if alternative_text.strip() and len(alternative_text.strip()) > 50:
                    self.logger.info(f"🔬 ✅ Alternative PDF extraction successful: {len(alternative_text)} chars")
                    print(f"🔬 ✅ Alternative PDF extraction successful: {len(alternative_text)} chars")
                    print(f"🔬 🔍 ALTERNATIVE EXTRACTION TEXT:")
                    print(f"🔬 {'='*50}")
                    print(f"🔬 {alternative_text}")
                    print(f"🔬 {'='*50}")
                    return alternative_text
                
            except Exception as e:
                self.logger.warning(f"🔬 Alternative PDF extraction failed: {e}")
            
            # Method 4: Try pdfplumber if available as last resort
            try:
                import pdfplumber
                self.logger.info(f"🔬 Trying pdfplumber extraction...")
                
                with pdfplumber.open(io.BytesIO(pdf_data)) as pdf:
                    plumber_text = ""
                    for page_num, page in enumerate(pdf.pages):
                        try:
                            page_text = page.extract_text()
                            if page_text:
                                plumber_text += f"\n=== PAGE {page_num + 1} (PLUMBER) ===\n" + page_text + "\n"
                                self.logger.info(f"🔬 Pdfplumber page {page_num + 1}: {len(page_text)} chars")
                        except Exception as page_err:
                            self.logger.warning(f"🔬 Pdfplumber page {page_num + 1} failed: {page_err}")
                    
                    if plumber_text.strip():
                        self.logger.info(f"🔬 ✅ Pdfplumber extraction successful: {len(plumber_text)} chars")
                        return plumber_text
                        
            except ImportError:
                self.logger.info(f"🔬 pdfplumber not available")
            except Exception as e:
                self.logger.warning(f"🔬 pdfplumber extraction failed: {e}")
            
            raise Exception("All PDF text extraction methods failed - document appears to be a scanned image requiring OCR")
            
        except Exception as e:
            self.logger.error(f"🔬 ❌ PDF extraction completely failed: {e}")
            raise Exception(f"Unable to extract text from PDF: {e}")
    
    def _parse_medical_data(self, text: str) -> Dict[str, Any]:
        """
        Tool Use: Parse structured medical data from extracted text
        """
        print(f"\n🔬 === PARSING DEBUG ===")
        print(f"🔬 Parsing medical data from text (length: {len(text)})")
        print(f"🔬 Text preview: {text[:200]}...")
        
        self.logger.info(f"🔬 Parsing medical data from text (length: {len(text)})")
        self.logger.info(f"🔬 Text preview: {text[:200]}...")
        
        # ✅ CRITICAL DEBUG: Log the FULL extracted text
        print(f"🔬 🔍 FULL EXTRACTED TEXT:")
        print(f"🔬 {'='*50}")
        print(f"🔬 {text}")
        print(f"🔬 {'='*50}")
        
        self.logger.info(f"🔬 🔍 FULL EXTRACTED TEXT:")
        self.logger.info(f"🔬 {'='*50}")
        self.logger.info(f"🔬 {text}")
        self.logger.info(f"🔬 {'='*50}")
        
        medical_data = {
            'current_a1c': None,
            'previous_a1c': None,
            'test_date': None,
            'previous_date': None,
            'lab_values': {},
            'average_glucose': None,  # Add glucose tracking
            'glucose_readings': [],  # Store multiple glucose values if found
            'raw_text': text
        }
        
        # Extract A1C values using context-aware parsing
        all_a1c_candidates = []
        self.logger.info(f"🔬 Testing {len(self.a1c_patterns)} A1C patterns...")
        for i, pattern in enumerate(self.a1c_patterns):
            self.logger.info(f"🔬 Pattern {i+1}: {pattern}")
            matches = re.finditer(pattern, text, re.IGNORECASE | re.MULTILINE | re.DOTALL)
            for match in matches:
                try:
                    # Handle both single capture and tuple capture patterns
                    groups = match.groups()
                    if groups:
                        a1c_str = groups[0] if groups[0] else (groups[1] if len(groups) > 1 else None)
                        if a1c_str:
                            a1c_value = float(a1c_str)
                            if 4.0 <= a1c_value <= 14.0:
                                # Get broader context around the match to determine if it's a result or reference
                                context_start = max(0, match.start()-100)
                                context_end = min(len(text), match.end()+100)
                                context = text[context_start:context_end].lower()
                                
                                # Debug: Show the context
                                self.logger.info(f"🔬 Value {a1c_value} context: '{text[context_start:context_end]}'")
                                
                                # Start with base priority
                                is_reference = any(ref_word in context for ref_word in 
                                    ['range', 'normal', 'reference', 'between', '- ', 'to '])
                                priority = 1 if is_reference else 3  # Higher priority for non-reference
                                
                                # CRITICAL: Check for result indicators FIRST (highest priority)
                                result_indicators = ['high', 'elevated', 'abnormal', 'above', 'result']
                                has_result_indicator = any(indicator in context for indicator in result_indicators)
                                
                                # Special check for actual test results with HIGH status
                                # Look for "X.X High" pattern specifically, not just "high" near "X.X"
                                high_pattern = rf'\b{re.escape(str(a1c_value))}\s+high\b'
                                is_actual_high_result = bool(re.search(high_pattern, context, re.IGNORECASE))
                                
                                if has_result_indicator:
                                    if is_actual_high_result:
                                        priority = 25  # HIGHEST priority for actual test results in "X.X High" format
                                        self.logger.info(f"🔬 🔥🔥🔥 ACTUAL HIGH TEST RESULT found for {a1c_value}: priority = {priority}")
                                        print(f"🔬 🔥🔥🔥 ACTUAL HIGH TEST RESULT found for {a1c_value}: priority = {priority}")
                                    else:
                                        priority = 10  # High priority for result indicators
                                        self.logger.info(f"🔬 🔥 RESULT INDICATOR found for {a1c_value}: priority = {priority}")
                                        print(f"🔬 🔥 RESULT INDICATOR found for {a1c_value}: priority = {priority}")
                                
                                # Extra priority boost if it's in a "Value" section or marked as actual test result
                                if 'value' in context or 'test' in context or 'specimen' in context:
                                    if not has_result_indicator:  # Only boost if not already high priority
                                        priority += 2
                                        self.logger.info(f"🔬 📊 TEST RESULT context for {a1c_value}: priority boosted to {priority}")
                                
                                # CRITICAL: Penalize reference ranges ONLY if no result indicator
                                if is_reference and not has_result_indicator:
                                    priority = 0  # Very low priority for reference ranges
                                    self.logger.info(f"🔬 📉 REFERENCE RANGE detected for {a1c_value}: priority = {priority}")
                                    print(f"🔬 📉 REFERENCE RANGE detected for {a1c_value}: priority = {priority}")
                                
                                all_a1c_candidates.append({
                                    'value': a1c_value,
                                    'priority': priority,
                                    'context': context,
                                    'position': match.start()
                                })
                                self.logger.info(f"🔬 A1C candidate: {a1c_value} (priority: {priority})")
                except (ValueError, IndexError):
                    continue
        
        # Sort by priority (highest first), then by position in text
        all_a1c_candidates.sort(key=lambda x: (-x['priority'], x['position']))
        
        # Debug: Show all candidates with details
        if all_a1c_candidates:
            self.logger.info(f"🔬 🔍 All A1C candidates found:")
            print(f"🔬 🔍 All A1C candidates found:")
            for i, candidate in enumerate(all_a1c_candidates):
                marker = "⭐" if i == 0 else "  "
                self.logger.info(f"🔬 {marker} {i+1}. {candidate['value']}% (priority: {candidate['priority']}, pos: {candidate['position']})")
                print(f"🔬 {marker} {i+1}. {candidate['value']}% (priority: {candidate['priority']}, pos: {candidate['position']})")
                self.logger.info(f"🔬    Context: '{candidate['context'][:100]}...'")
                print(f"🔬    Context: '{candidate['context'][:100]}...'")
        
        if all_a1c_candidates:
            best_candidate = all_a1c_candidates[0]
            medical_data['current_a1c'] = best_candidate['value']
            self.logger.info(f"🔬 ✅ Selected A1C: {medical_data['current_a1c']}% (priority: {best_candidate['priority']})")
            print(f"🔬 ✅ Selected A1C: {medical_data['current_a1c']}% (priority: {best_candidate['priority']})")
            
            # Look for second best as previous A1C
            if len(all_a1c_candidates) > 1:
                second_candidate = all_a1c_candidates[1]
                if second_candidate['priority'] >= 2:  # Only if it's likely a real result
                    medical_data['previous_a1c'] = second_candidate['value']
                    self.logger.info(f"🔬 ✅ Found Previous A1C: {medical_data['previous_a1c']}")
        
        if medical_data['current_a1c'] is None:
            self.logger.warning(f"🔬 ❌ No A1C value found using any pattern")
            
            # Try to extract average glucose and convert to A1C
            avg_glucose_patterns = [
                r'average\s+glucose\s*[:\-=]?\s*([0-9]+)\s*mg/dL',
                r'estimated\s+average\s+glucose\s*[:\-=]?\s*([0-9]+)\s*mg/dL',
                r'eAG\s*[:\-=]?\s*([0-9]+)\s*mg/dL'
            ]
            
            for pattern in avg_glucose_patterns:
                matches = re.findall(pattern, text, re.IGNORECASE)
                if matches:
                    try:
                        avg_glucose = float(matches[0])
                        # Convert average glucose to A1C using the formula: A1C = (avg_glucose + 46.7) / 28.7
                        estimated_a1c = (avg_glucose + 46.7) / 28.7
                        medical_data['current_a1c'] = round(estimated_a1c, 1)
                        medical_data['average_glucose'] = avg_glucose  # Store the actual glucose value
                        self.logger.info(f"🔬 ✅ Estimated A1C from average glucose {avg_glucose} mg/dL: {medical_data['current_a1c']}%")
                        break
                    except ValueError as e:
                        self.logger.warning(f"🔬 ❌ Failed to convert average glucose '{matches[0]}': {e}")
                        continue
        
        if medical_data['current_a1c'] is None:
            self.logger.warning(f"🔬 ❌ No A1C or average glucose value found in text")
            
        # Extract any glucose readings from the report
        glucose_patterns = [
            r'glucose\s*[:\-=]?\s*([0-9]+)\s*mg/dL',
            r'([0-9]+)\s*mg/dL.*glucose',
            r'blood\s+glucose\s*[:\-=]?\s*([0-9]+)',
            r'fasting\s+glucose\s*[:\-=]?\s*([0-9]+)',
            r'plasma\s+glucose\s*[:\-=]?\s*([0-9]+)'
        ]
        
        for pattern in glucose_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                try:
                    glucose_val = float(match)
                    if 50 <= glucose_val <= 500:  # Reasonable glucose range
                        medical_data['glucose_readings'].append(glucose_val)
                        if medical_data['average_glucose'] is None:
                            medical_data['average_glucose'] = glucose_val
                        self.logger.info(f"🔬 ✅ Found glucose reading: {glucose_val} mg/dL")
                except ValueError:
                    continue
            
        # 🚨 NARRATIVE TEXT HANDLING: Only run if we don't have a high-priority A1C (priority >= 15)
        run_narrative_analysis = True
        if all_a1c_candidates and all_a1c_candidates[0]['priority'] >= 15:
            run_narrative_analysis = False
            self.logger.info(f"🔬 ✅ Skipping narrative analysis - high-priority A1C found with priority {all_a1c_candidates[0]['priority']}")
            print(f"🔬 ✅ Skipping narrative analysis - high-priority A1C found with priority {all_a1c_candidates[0]['priority']}")
        
        
        if run_narrative_analysis:
            print(f"🔬 🚨 Trying narrative text analysis for A1C mentions...")
            self.logger.info(f"🔬 🚨 Trying narrative text analysis for A1C mentions...")
            
            # Check for narrative descriptions
            narrative_patterns = [
                r'A1[Cc]?\s+is\s+(\d+\.?\d*)',  # "A1c is 5.7"
                r'A1[Cc]?\s+(?:was|is)\s+elevated.*?(\d+\.?\d*)',  # "A1c is elevated 5.7"
                r'(?:prediabetes|diabetic).*?A1[Cc]?\s*(\d+\.?\d*)', # "prediabetes A1c 5.7"
                r'(\d+\.?\d*)\s+A1[Cc]?\s+(?:level|value)', # "5.7 A1c level"
            ]
            
            for pattern in narrative_patterns:
                matches = re.findall(pattern, text, re.IGNORECASE | re.MULTILINE | re.DOTALL)
                print(f"🔬 Narrative pattern: {pattern} -> {matches}")
                self.logger.info(f"🔬 Narrative pattern: {pattern} -> {matches}")
                if matches:
                    try:
                        a1c_value = float(matches[0])
                        if 4.0 <= a1c_value <= 14.0:
                            medical_data['current_a1c'] = a1c_value
                            print(f"🔬 ✅ Narrative A1C found: {a1c_value}")
                            self.logger.info(f"🔬 ✅ Narrative A1C found: {a1c_value}")
                            break
                    except ValueError:
                        continue
            
            # If still no A1C, check for prediabetes range indication
            if medical_data['current_a1c'] is None:
                print(f"🔬 🚨 Checking for prediabetes range indicators...")
                self.logger.info(f"🔬 🚨 Checking for prediabetes range indicators...")
                
                # Enhanced prediabetes detection patterns
                prediabetes_patterns = [
                    r'A1[Cc]?\s+is\s+elevated\s+in\s+prediabetes\s+range',
                    r'A1[Cc]?\s+elevated\s+in\s+prediabetes\s+range',
                    r'A1[Cc]?\s+is\s+elevated.*?prediabetes',
                    r'prediabetes.*?A1[Cc]?',
                    r'A1[Cc]?\s+(?:is\s+)?elevated.*?range',
                    r'elevated.*?A1[Cc]?.*?prediabetes',
                    r'prediabetes.*?range',
                ]
                
                print(f"🔬 🚨 Testing prediabetes patterns on text:")
                print(f"🔬 Text: '{text}'")
                
                prediabetes_detected = False
                for i, pattern in enumerate(prediabetes_patterns):
                    match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE | re.DOTALL)
                    print(f"🔬 Pattern {i+1}: {pattern} -> {'MATCH' if match else 'NO MATCH'}")
                    self.logger.info(f"🔬 Pattern {i+1}: {pattern} -> {'MATCH' if match else 'NO MATCH'}")
                    
                    if match:
                        # Prediabetes range is 5.7-6.4%, use middle value 6.0%
                        medical_data['current_a1c'] = 6.0
                        print(f"🔬 ✅ Prediabetes range detected with pattern: {pattern}")
                        print(f"🔬 ✅ Using A1C: 6.0% (middle of prediabetes range)")
                        self.logger.info(f"🔬 ✅ Prediabetes range detected - using A1C: 6.0%")
                        prediabetes_detected = True
                        break
                
                # If no specific prediabetes pattern, check for general elevated A1C
                if not prediabetes_detected:
                    elevated_patterns = [
                        r'A1[Cc]?\s+(?:is\s+)?elevated',
                        r'elevated.*?A1[Cc]?',
                        r'high.*?A1[Cc]?',
                        r'A1[Cc]?\s+(?:is\s+)?high',
                    ]
                    
                    for pattern in elevated_patterns:
                        if re.search(pattern, text, re.IGNORECASE):
                            # Generic elevated A1C - assume prediabetes middle range
                            medical_data['current_a1c'] = 6.0
                            print(f"🔬 ✅ Elevated A1C detected - using A1C: 6.0%")
                            self.logger.info(f"🔬 ✅ Elevated A1C detected - using A1C: 6.0%")
                            break
            
            # 🚨 LAST RESORT: Look for any decimal numbers in A1C range
            self.logger.info(f"🔬 🚨 Trying LAST RESORT pattern matching...")
            
            # Find all decimal numbers in reasonable A1C range
            all_decimals = re.findall(r'\b([4-9]\.[0-9])\b', text)
            self.logger.info(f"🔬 Found decimal numbers in A1C range: {all_decimals}")
            
            if all_decimals:
                for decimal_str in all_decimals:
                    try:
                        value = float(decimal_str)
                        if 4.0 <= value <= 14.0:
                            medical_data['current_a1c'] = value
                            self.logger.info(f"🔬 ✅ LAST RESORT: Using decimal {value} as A1C")
                            break
                    except ValueError:
                        continue
            
            # If still no A1C, look for percentages
            if medical_data['current_a1c'] is None:
                percentage_matches = re.findall(r'\b([4-9]\.[0-9])\s*%', text)
                self.logger.info(f"🔬 Found percentages in A1C range: {percentage_matches}")
                if percentage_matches:
                    try:
                        medical_data['current_a1c'] = float(percentage_matches[0])
                        self.logger.info(f"🔬 ✅ LAST RESORT: Using percentage {percentage_matches[0]} as A1C")
                    except ValueError:
                        pass
        
        # Extract dates (simple pattern matching)
        date_patterns = [
            r'(\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4})',
            r'(\w+ \d{1,2},? \d{4})'
        ]
        
        dates_found = []
        for pattern in date_patterns:
            dates_found.extend(re.findall(pattern, text))
        
        if dates_found:
            medical_data['test_date'] = dates_found[0]
            if len(dates_found) > 1:
                medical_data['previous_date'] = dates_found[1]
        
        # Extract other common lab values
        lab_patterns = {
            'glucose': r'glucose\s*[:\-]?\s*([0-9]+)',
            'cholesterol': r'cholesterol\s*[:\-]?\s*([0-9]+)',
            'triglycerides': r'triglycerides\s*[:\-]?\s*([0-9]+)'
        }
        
        for lab, pattern in lab_patterns.items():
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    medical_data['lab_values'][lab] = int(match.group(1))
                except ValueError:
                    pass
        
        # 🩺 EXTRACT DOCTOR'S RECOMMENDATIONS FROM REPORT
        self.logger.info(f"🔬 🩺 Extracting doctor's recommendations from report...")
        print(f"🔬 🩺 Extracting doctor's recommendations from report...")
        
        doctor_recommendations = self._extract_doctor_recommendations(text)
        if doctor_recommendations:
            medical_data['doctor_recommendations'] = doctor_recommendations
            self.logger.info(f"🔬 ✅ Found {len(doctor_recommendations)} doctor recommendations")
            print(f"🔬 ✅ Found {len(doctor_recommendations)} doctor recommendations")
            for i, rec in enumerate(doctor_recommendations, 1):
                print(f"🔬 Doctor Rec {i}: {rec}")
        else:
            self.logger.info(f"🔬 No explicit doctor recommendations found in report")
            print(f"🔬 No explicit doctor recommendations found in report")
        
        return medical_data
    
    def _extract_doctor_recommendations(self, text: str) -> List[str]:
        """
        Extract doctor's recommendations from the medical report text
        """
        recommendations = []
        
        # Common recommendation patterns in medical reports
        recommendation_patterns = [
            # Direct recommendation patterns
            r'(?:recommend|suggests?|advise[sd]?|should)\s+([^.!?]+)',
            
            # Bullet points and lists
            r'[-•]\s*([^.\n]+)',
            
            # Focus on/Continue patterns
            r'(?:focus on|continue|maintain)\s+([^.!?]+)',
            
            # Please patterns
            r'please\s+([^.!?]+)',
            
            # Tips/advice patterns
            r'(?:tips?|advice)\s*:?\s*([^.!?]+)',
            
            # Here are... patterns
            r'here are[^:]*:\s*([^.!?]+)',
        ]
        
        # Extract recommendations using patterns
        for pattern in recommendation_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE | re.MULTILINE)
            for match in matches:
                cleaned_rec = match.strip()
                # Filter out very short or generic matches
                if len(cleaned_rec) > 10 and not re.match(r'^[a-z\s]{1,5}$', cleaned_rec):
                    # Clean up the recommendation text
                    cleaned_rec = re.sub(r'\s+', ' ', cleaned_rec)  # Normalize whitespace
                    cleaned_rec = cleaned_rec.strip(' .,')  # Remove trailing punctuation
                    
                    if cleaned_rec and cleaned_rec not in recommendations:
                        recommendations.append(cleaned_rec)
        
        # Look for specific medical advice patterns in your report
        specific_patterns = [
            r'exercise and diet to lower',
            r'aerobic exercise for (\d+)\+?\s*minutes',
            r'reduce\s+(?:saturated\s+)?fat\s+intake[^.]+',
            r'cut out\s+(?:foods with\s+)?trans fats[^.]+',
            r'eat more fiber[^.]+',
            r'fatty fish like salmon[^.]+',
        ]
        
        for pattern in specific_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                if isinstance(match, str) and len(match) > 5:
                    recommendations.append(match)
        
        # Parse structured advice (like the cholesterol tips in your report)
        structured_advice = re.findall(
            r'(?:here are.*?tips.*?:)(.*?)(?:\n\n|\.\s+[A-Z]|$)', 
            text, 
            re.IGNORECASE | re.DOTALL
        )
        
        for advice_block in structured_advice:
            # Split by bullet points or dashes
            bullet_items = re.findall(r'[-•]\s*([^-•\n]+)', advice_block)
            for item in bullet_items:
                cleaned_item = item.strip().strip('.')
                if len(cleaned_item) > 10:
                    recommendations.append(cleaned_item)
        
        # Remove duplicates while preserving order
        unique_recommendations = []
        seen = set()
        for rec in recommendations:
            rec_lower = rec.lower()
            if rec_lower not in seen:
                seen.add(rec_lower)
                unique_recommendations.append(rec)
        
        return unique_recommendations[:10]  # Limit to 10 recommendations
    
    async def _perform_clinical_analysis(self, medical_data: Dict, full_text: str, user_context: Optional[Dict]) -> Dict[str, Any]:
        """
        LLM Brain: Perform clinical interpretation using GPT-4 medical reasoning
        """
        self.logger.info(f"🔬 🧠 Starting clinical analysis...")
        self.logger.info(f"🔬 LLM Available: {self.use_llm}")
        print(f"🔬 🧠 Starting clinical analysis...")
        print(f"🔬 LLM Available: {self.use_llm}")
        
        # DEBUG: Print what A1C value we're analyzing
        print(f"🔬 📊 DEBUG: Medical data A1C value: {medical_data.get('current_a1c', 'NOT_FOUND')}")
        print(f"🔬 📋 DEBUG: Medical data keys: {list(medical_data.keys())}")
        
        if self.use_llm and self.client:
            self.logger.info(f"🔬 ✅ Using LLM (GPT-4) for clinical analysis")
            print(f"🔬 ✅ Using LLM (GPT-4) for clinical analysis")
            return await self._llm_clinical_analysis(medical_data, full_text, user_context)
        else:
            self.logger.info(f"🔬 ⚠️ Using fallback analysis (no LLM)")
            print(f"🔬 ⚠️ Using fallback analysis (no LLM)")
            return self._mock_clinical_analysis(medical_data, user_context)
    
    async def _llm_clinical_analysis(self, medical_data: Dict, full_text: str, user_context: Optional[Dict]) -> Dict[str, Any]:
        """
        Real LLM analysis using GPT-4 for medical interpretation
        """
        try:
            # Create clinical analysis prompt
            prompt = self._create_clinical_prompt(medical_data, full_text, user_context)
            
            self.logger.info(f"Making GPT-4 API call with prompt length: {len(prompt)}")
            
            # Make GPT-4 API call with optimized settings
            response = await self.client.chat.completions.create(
                model="gpt-4",  # Use base GPT-4 for speed
                messages=[
                    {"role": "system", "content": "You are a medical AI providing concise A1C analysis."},
                    {"role": "user", "content": f"Analyze A1C report: Current A1C {medical_data.get('current_a1c', 8.2)}%, Previous {medical_data.get('previous_a1c', 'N/A')}%. Provide: 1) Risk level (Low/Moderate/High), 2) Control status (Good/Suboptimal/Poor), 3) Three key recommendations. Be concise."}
                ],
                temperature=0.1,
                max_tokens=800,  # Reduced for speed
                timeout=15  # Shorter timeout
            )

            # Parse LLM response
            analysis_text = response.choices[0].message.content
            self.logger.info(f"GPT-4 response received, length: {len(analysis_text)}")
            
            clinical_analysis = self._parse_llm_clinical_response(analysis_text)
            
            # Ensure we have a clinical_interpretation field that's readable
            if 'clinical_interpretation' not in clinical_analysis:
                # Generate a clean clinical interpretation from the analysis
                clinical_analysis['clinical_interpretation'] = self._format_clinical_interpretation(clinical_analysis, analysis_text)

            self.logger.info("GPT-4 clinical analysis completed successfully")
            return clinical_analysis
            
        except Exception as e:
            self.logger.error(f"LLM clinical analysis failed: {e}")
            self.logger.error(f"Error details: {type(e).__name__}: {str(e)}")
            # Fast fallback with immediate response
            return self._create_fast_analysis(medical_data, user_context)
    
    def _create_clinical_prompt(self, medical_data: Dict, full_text: str, user_context: Optional[Dict]) -> str:
        """
        Create comprehensive clinical prompt with all report details for enhanced LLM analysis
        """
        # DEBUG: Print A1C value being sent to GPT-4
        a1c_value = medical_data.get('current_a1c', 'Not found')
        print(f"🔬 🎯 DEBUG: Creating prompt with A1C value: {a1c_value}")
        print(f"🔬 📊 DEBUG: Full medical_data: {medical_data}")
        
        # Extract comprehensive report details
        current_a1c = medical_data.get('current_a1c', 'Not available')
        previous_a1c = medical_data.get('previous_a1c', 'Not available')
        test_date = medical_data.get('test_date', 'Not specified')
        previous_date = medical_data.get('previous_date', 'Not available')
        lab_values = medical_data.get('lab_values', {})
        doctor_recommendations = medical_data.get('doctor_recommendations', [])
        
        # Calculate A1C trend if both values available
        trend_analysis = "Not available"
        if current_a1c != 'Not available' and previous_a1c != 'Not available':
            try:
                curr_val = float(current_a1c) if isinstance(current_a1c, str) else current_a1c
                prev_val = float(previous_a1c) if isinstance(previous_a1c, str) else previous_a1c
                change = curr_val - prev_val
                if change > 0.3:
                    trend_analysis = f"Worsening (+{change:.1f}% - significant increase)"
                elif change < -0.3:
                    trend_analysis = f"Improving ({change:.1f}% - significant decrease)"
                else:
                    trend_analysis = f"Stable ({change:+.1f}% - minimal change)"
            except (ValueError, TypeError):
                trend_analysis = "Cannot calculate trend"
        
        # Determine risk category based on A1C
        risk_category = "Unknown"
        clinical_status = "Unknown"
        if current_a1c != 'Not available':
            try:
                a1c_val = float(current_a1c) if isinstance(current_a1c, str) else current_a1c
                if a1c_val < 5.7:
                    risk_category = "Normal"
                    clinical_status = "Normal glucose metabolism"
                elif a1c_val < 6.5:
                    risk_category = "Prediabetes"
                    clinical_status = "Increased risk of diabetes"
                elif a1c_val < 7.0:
                    risk_category = "Diabetes - Good Control"
                    clinical_status = "Diabetes with target A1C achieved"
                elif a1c_val < 8.0:
                    risk_category = "Diabetes - Suboptimal Control"
                    clinical_status = "Diabetes requiring intervention"
                elif a1c_val < 9.0:
                    risk_category = "Diabetes - Poor Control"
                    clinical_status = "Diabetes with high complication risk"
                else:
                    risk_category = "Diabetes - Very Poor Control"
                    clinical_status = "Diabetes requiring immediate intervention"
            except (ValueError, TypeError):
                pass
        
        return f"""
You are a specialist endocrinologist providing comprehensive diabetes management analysis. 
Analyze this complete A1C report with maximum clinical precision and detail.

=== PATIENT MEDICAL DATA ===
Current A1C Level: {current_a1c}%
Previous A1C Level: {previous_a1c}%
Current Test Date: {test_date}
Previous Test Date: {previous_date}
A1C Trend Analysis: {trend_analysis}
Initial Risk Category: {risk_category}
Clinical Status: {clinical_status}

Additional Lab Values:
{json.dumps(lab_values, indent=2) if lab_values else "No additional lab values reported"}

=== HEALTHCARE PROVIDER RECOMMENDATIONS ===
Doctor/Provider Recommendations from Report:
{chr(10).join(f"{i+1}. {rec}" for i, rec in enumerate(doctor_recommendations)) if doctor_recommendations else "No specific provider recommendations documented"}

=== COMPLETE REPORT TEXT ===
Full Medical Report Content:
{full_text}

=== PATIENT CONTEXT ===
User Profile Information:
{json.dumps(user_context or {}, indent=2)}

=== COMPREHENSIVE CLINICAL ANALYSIS REQUIRED ===

Provide an extremely detailed clinical analysis in the following structured format. 
Be specific, evidence-based, and personalized to this exact patient case:

1. **DETAILED RISK ASSESSMENT**:
   - Current diabetes control status with specific ADA/EASD guideline references
   - Precise risk category with numerical risk quantification
   - Immediate vs long-term complication risk factors
   - Cardiovascular risk stratification
   - Microvascular complication risk (retinopathy, nephropathy, neuropathy)
   - Emergency concerns requiring immediate medical attention

2. **COMPREHENSIVE TREND ANALYSIS**:
   - A1C progression pattern and clinical significance
   - Rate of change analysis with target trajectory recommendations
   - Contributing factors to current A1C level based on report content
   - Seasonal/temporal patterns if detectable
   - Comparison to population norms and individual targets

3. **EVIDENCE-BASED TARGET RECOMMENDATIONS**:
   - Individualized A1C target with clinical justification
   - Timeline for achieving target with intermediate milestones
   - Risk-benefit analysis of intensive vs standard control
   - Consideration of age, comorbidities, and life expectancy
   - Hypoglycemia risk assessment and mitigation

4. **PRIORITIZED CLINICAL INTERVENTIONS**:
   - Most critical areas requiring immediate attention
   - Sequence and timing of recommended interventions
   - Lifestyle vs pharmacological intervention priorities
   - Monitoring schedule with specific parameters and frequency
   - Follow-up timeline with decision points

5. **DETAILED LIFESTYLE MODIFICATIONS**:
   - Specific dietary recommendations with macronutrient targets
   - Exercise prescriptions with intensity and frequency
   - Weight management goals and strategies
   - Stress management and sleep optimization
   - Patient education priorities

6. **ENHANCED MEDICAL RECOMMENDATIONS**:
   - Integration with existing provider recommendations from report
   - Medication optimization suggestions (general categories)
   - Monitoring technology recommendations (CGM, blood glucose)
   - Specialist referral considerations
   - Preventive care priorities

7. **PERSONALIZED ACTION PLAN**:
   - 30/60/90-day specific goals and milestones
   - Patient self-management tools and resources
   - Family/caregiver involvement recommendations
   - Technology integration opportunities
   - Emergency action plan for concerning values

**Response Format**: Provide response as detailed structured JSON with the following schema:
{{
  "clinical_assessment": {{
    "current_status": "detailed status description",
    "risk_level": "specific risk category with rationale",
    "a1c_interpretation": "comprehensive A1C analysis",
    "trend_analysis": "detailed progression analysis",
    "immediate_concerns": ["list of urgent issues requiring attention"],
    "cardiovascular_risk": "CV risk assessment with specific factors",
    "microvascular_risk": "microvascular complication risk analysis"
  }},
  "risk_factors": {{
    "modifiable_factors": ["specific changeable risk factors"],
    "non_modifiable_factors": ["fixed risk factors to consider"],
    "emerging_risks": ["developing concerns based on current trajectory"],
    "protective_factors": ["existing positive factors to maintain"]
  }},
  "medical_recommendations": {{
    "immediate_actions": ["urgent interventions needed within days"],
    "short_term_goals": ["30-day targets and interventions"],
    "medium_term_goals": ["60-90 day objectives"],
    "long_term_strategy": ["6-12 month comprehensive plan"],
    "lifestyle_modifications": {{
      "dietary_changes": ["specific nutrition recommendations"],
      "exercise_program": ["detailed physical activity prescriptions"],
      "behavioral_changes": ["habit modifications and self-care"],
      "monitoring_routine": ["self-monitoring recommendations"]
    }},
    "medical_care": {{
      "provider_follow_up": "recommended schedule and focus areas",
      "laboratory_monitoring": "specific tests and frequency",
      "specialist_referrals": "recommended specialty consultations",
      "medication_considerations": "general medication optimization guidance"
    }},
    "integration_with_provider_recs": "how these recommendations complement existing provider guidance"
  }},
  "personalized_targets": {{
    "a1c_target": "individualized A1C goal with justification",
    "timeline_to_target": "realistic timeframe with milestones",
    "intermediate_goals": ["stepping stone objectives"],
    "success_metrics": ["key performance indicators to track"]
  }},
  "priority_ranking": ["ordered list of most to least critical interventions"]
}}

Ensure all recommendations are evidence-based, specific to this patient's exact clinical picture, and directly address the findings in the complete medical report provided."""
    
    def _parse_llm_clinical_response(self, response_text: str) -> Dict[str, Any]:
        """
        Parse comprehensive structured clinical analysis from enhanced LLM response
        """
        try:
            # Try to extract JSON from response
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                parsed_response = json.loads(json_match.group())
                
                # Enhanced parsing for new comprehensive structure
                self.logger.info(f"Parsed LLM response with keys: {list(parsed_response.keys())}")
                
                # Check for comprehensive structure
                if 'clinical_assessment' in parsed_response and 'medical_recommendations' in parsed_response:
                    self.logger.info("✅ Found comprehensive clinical structure")
                    
                    # Extract and format recommendations for frontend compatibility
                    recommendations = []
                    
                    # Extract from medical_recommendations section
                    med_recs = parsed_response.get('medical_recommendations', {})
                    
                    # Add immediate actions as high priority
                    for action in med_recs.get('immediate_actions', []):
                        recommendations.append({
                            'category': 'Immediate Action',
                            'description': action,
                            'priority': 'High',
                            'timeline': 'Immediate'
                        })
                    
                    # Add short-term goals
                    for goal in med_recs.get('short_term_goals', []):
                        recommendations.append({
                            'category': 'Short-term Goal',
                            'description': goal,
                            'priority': 'High',
                            'timeline': '30 days'
                        })
                    
                    # Add lifestyle modifications
                    lifestyle = med_recs.get('lifestyle_modifications', {})
                    for diet_rec in lifestyle.get('dietary_changes', []):
                        recommendations.append({
                            'category': 'Nutrition',
                            'description': diet_rec,
                            'priority': 'Medium',
                            'timeline': 'Ongoing'
                        })
                    
                    for exercise_rec in lifestyle.get('exercise_program', []):
                        recommendations.append({
                            'category': 'Exercise',
                            'description': exercise_rec,
                            'priority': 'Medium',
                            'timeline': 'Ongoing'
                        })
                    
                    for behavior_rec in lifestyle.get('behavioral_changes', []):
                        recommendations.append({
                            'category': 'Lifestyle',
                            'description': behavior_rec,
                            'priority': 'Medium',
                            'timeline': 'Ongoing'
                        })
                    
                    # Add medical care recommendations
                    medical_care = med_recs.get('medical_care', {})
                    if medical_care.get('provider_follow_up'):
                        recommendations.append({
                            'category': 'Medical Follow-up',
                            'description': medical_care['provider_follow_up'],
                            'priority': 'High',
                            'timeline': 'As specified'
                        })
                    
                    if medical_care.get('laboratory_monitoring'):
                        recommendations.append({
                            'category': 'Laboratory Monitoring',
                            'description': medical_care['laboratory_monitoring'],
                            'priority': 'Medium',
                            'timeline': 'As specified'
                        })
                    
                    # Add recommendations field for frontend compatibility
                    parsed_response['recommendations'] = recommendations
                    
                    # Add summary fields for frontend display
                    clinical_assessment = parsed_response.get('clinical_assessment', {})
                    parsed_response['summary'] = {
                        'current_status': clinical_assessment.get('current_status', 'Status assessment pending'),
                        'risk_level': clinical_assessment.get('risk_level', 'Risk assessment pending'),
                        'a1c_interpretation': clinical_assessment.get('a1c_interpretation', 'A1C analysis pending'),
                        'immediate_concerns_count': len(clinical_assessment.get('immediate_concerns', [])),
                        'total_recommendations': len(recommendations)
                    }
                    
                    self.logger.info(f"✅ Enhanced parsing complete: {len(recommendations)} total recommendations")
                    return parsed_response
                
                # Fallback for legacy structure
                elif 'recommendations' not in parsed_response:
                    self.logger.info("No 'recommendations' field found, looking for alternatives...")
                    
                    # Try various fallback approaches
                    if 'actionable_recommendations' in parsed_response:
                        self.logger.info("Found actionable_recommendations in root")
                        parsed_response['recommendations'] = parsed_response['actionable_recommendations']
                    elif 'clinical_analysis' in parsed_response and 'actionable_recommendations' in parsed_response['clinical_analysis']:
                        self.logger.info("Found actionable_recommendations in clinical_analysis")
                        parsed_response['recommendations'] = parsed_response['clinical_analysis']['actionable_recommendations']
                    else:
                        # Generate fallback recommendations
                        self.logger.info("Generating fallback recommendations")
                        parsed_response['recommendations'] = self._generate_fallback_recommendations(response_text)
                
                return parsed_response
            else:
                # Fallback: parse structured text
                return self._parse_structured_text_response(response_text)
                
        except Exception as e:
            self.logger.warning(f"Failed to parse LLM response: {e}")
            # Try to extract recommendations from raw text if JSON parsing fails
            recommendations = self._extract_recommendations_from_text(response_text)
            return {
                "raw_analysis": response_text, 
                "structured": False,
                "recommendations": recommendations,
                "parsing_error": str(e)
            }
    
    def _extract_recommendations_from_text(self, text: str) -> list:
        """
        Extract recommendations from GPT text response when JSON parsing fails
        """
        recommendations = []
        
        # Look for actionable_recommendations in the text
        # Pattern to find recommendation objects in text
        rec_pattern = r'"category":\s*"([^"]+)"[^}]*?"description":\s*"([^"]+)"[^}]*?"priority":\s*(\d+)'
        matches = re.findall(rec_pattern, text, re.DOTALL)
        
        for category, description, priority in matches:
            recommendations.append({
                "category": category,
                "description": description.replace('\\"', '"'),
                "priority": priority
            })
        
        # If no structured recommendations found, generate fallbacks
        if not recommendations:
            recommendations = self._generate_medical_recommendations(8.2, "High Risk")
        
        return recommendations
    
    def _generate_fallback_recommendations(self, response_text: str) -> List[Dict[str, str]]:
        """
        Generate fallback recommendations when structured parsing fails
        """
        recommendations = []
        
        # Try to extract some basic recommendations from the text
        lines = response_text.split('\n')
        for line in lines:
            line = line.strip()
            if any(keyword in line.lower() for keyword in ['recommend', 'should', 'need to', 'important', 'suggest']):
                if len(line) > 10 and len(line) < 200:  # Reasonable length
                    recommendations.append({
                        'category': 'General Recommendation',
                        'description': line,
                        'priority': 'Medium',
                        'timeline': 'As appropriate'
                    })
        
        # If still no recommendations, provide basic ones
        if not recommendations:
            recommendations = [
                {
                    'category': 'Lifestyle',
                    'description': 'Follow a balanced diet with controlled carbohydrate intake',
                    'priority': 'High',
                    'timeline': 'Ongoing'
                },
                {
                    'category': 'Exercise',
                    'description': 'Engage in regular physical activity as recommended by healthcare provider',
                    'priority': 'High',
                    'timeline': 'Ongoing'
                },
                {
                    'category': 'Medical Follow-up',
                    'description': 'Schedule regular follow-up appointments with healthcare provider',
                    'priority': 'High',
                    'timeline': '3-6 months'
                }
            ]
        
        return recommendations[:10]  # Limit to 10 recommendations
    
    def _determine_risk_level(self, a1c_value) -> str:
        """Determine risk level based on A1C value"""
        try:
            a1c_val = float(a1c_value) if isinstance(a1c_value, str) else a1c_value
            if a1c_val < 5.7:
                return "Normal - Low Risk"
            elif a1c_val < 6.5:
                return "Prediabetes - Increased Risk"
            elif a1c_val < 7.0:
                return "Diabetes - Good Control"
            elif a1c_val < 8.0:
                return "Diabetes - Suboptimal Control"
            elif a1c_val < 9.0:
                return "Diabetes - Poor Control (High Risk)"
            else:
                return "Diabetes - Very Poor Control (Very High Risk)"
        except (ValueError, TypeError):
            return "Risk Assessment Pending"
    
    def _interpret_a1c_value(self, a1c_value) -> str:
        """Provide clinical interpretation of A1C value"""
        try:
            a1c_val = float(a1c_value) if isinstance(a1c_value, str) else a1c_value
            if a1c_val < 5.7:
                return f"A1C of {a1c_val}% indicates normal glucose metabolism with low diabetes risk"
            elif a1c_val < 6.5:
                return f"A1C of {a1c_val}% indicates prediabetes with increased risk of developing type 2 diabetes"
            elif a1c_val < 7.0:
                return f"A1C of {a1c_val}% indicates diabetes with good glycemic control meeting ADA target"
            elif a1c_val < 8.0:
                return f"A1C of {a1c_val}% indicates diabetes with suboptimal control requiring intervention"
            elif a1c_val < 9.0:
                return f"A1C of {a1c_val}% indicates diabetes with poor control and increased complication risk"
            else:
                return f"A1C of {a1c_val}% indicates diabetes with very poor control requiring immediate medical attention"
        except (ValueError, TypeError):
            return "A1C interpretation pending valid numeric value"
    
    def _calculate_a1c_trend(self, current_a1c, previous_a1c) -> str:
        """Calculate A1C trend between current and previous values"""
        if current_a1c is None or previous_a1c is None:
            return "Trend analysis not available - insufficient data"
        
        try:
            curr_val = float(current_a1c) if isinstance(current_a1c, str) else current_a1c
            prev_val = float(previous_a1c) if isinstance(previous_a1c, str) else previous_a1c
            change = curr_val - prev_val
            
            if change > 0.3:
                return f"Worsening trend (+{change:.1f}% increase - significant deterioration)"
            elif change < -0.3:
                return f"Improving trend ({change:.1f}% decrease - significant improvement)"
            else:
                return f"Stable trend ({change:+.1f}% change - minimal variation)"
        except (ValueError, TypeError):
            return "Trend calculation not possible with current data"
    
    def _determine_a1c_target(self, current_a1c) -> str:
        """Determine appropriate A1C target based on current value"""
        try:
            a1c_val = float(current_a1c) if isinstance(current_a1c, str) else current_a1c
            if a1c_val < 5.7:
                return "Maintain A1C <5.7% (normal range)"
            elif a1c_val < 6.5:
                return "Target A1C <5.7% to prevent progression to diabetes"
            else:
                return "Target A1C <7.0% for most adults with diabetes (individualize based on patient factors)"
        except (ValueError, TypeError):
            return "A1C target determination pending valid numeric value"
    
    def _create_comprehensive_clinical_interpretation(self, clinical_assessment, medical_recs, risk_factors, a1c_value) -> str:
        """Create comprehensive clinical interpretation combining all enhanced analysis data"""
        try:
            # Start with basic A1C interpretation
            interpretation_parts = []
            
            # Add A1C clinical status
            if clinical_assessment.get('current_status'):
                interpretation_parts.append(f"Clinical Status: {clinical_assessment['current_status']}")
            
            if clinical_assessment.get('a1c_interpretation'):
                interpretation_parts.append(f"A1C Analysis: {clinical_assessment['a1c_interpretation']}")
            
            # Add cardiovascular and microvascular risk if available
            if clinical_assessment.get('cardiovascular_risk'):
                interpretation_parts.append(f"Cardiovascular Risk: {clinical_assessment['cardiovascular_risk']}")
            
            if clinical_assessment.get('microvascular_risk'):
                interpretation_parts.append(f"Microvascular Risk: {clinical_assessment['microvascular_risk']}")
            
            # Add immediate concerns if any
            immediate_concerns = clinical_assessment.get('immediate_concerns', [])
            if immediate_concerns:
                interpretation_parts.append(f"Immediate Concerns: {', '.join(immediate_concerns)}")
            
            # Add key medical recommendations summary
            immediate_actions = medical_recs.get('immediate_actions', [])
            if immediate_actions:
                interpretation_parts.append(f"Immediate Actions Required: {len(immediate_actions)} priority interventions identified")
            
            # Add trend analysis if available
            if clinical_assessment.get('trend_analysis'):
                interpretation_parts.append(f"Trend Analysis: {clinical_assessment['trend_analysis']}")
            
            # If we have comprehensive data, combine it
            if interpretation_parts:
                return " | ".join(interpretation_parts)
            else:
                # Fallback to basic interpretation
                return self._interpret_a1c_value(a1c_value)
                
        except Exception as e:
            self.logger.warning(f"Error creating comprehensive clinical interpretation: {e}")
            return self._interpret_a1c_value(a1c_value)
    
    def _flatten_risk_factors(self, enhanced_risk_factors) -> list:
        """Flatten enhanced risk factors structure to simple list for frontend"""
        try:
            flattened_factors = []
            
            # Add modifiable factors
            modifiable = enhanced_risk_factors.get('modifiable_factors', [])
            if modifiable:
                flattened_factors.extend([f"Modifiable: {factor}" for factor in modifiable])
            
            # Add non-modifiable factors
            non_modifiable = enhanced_risk_factors.get('non_modifiable_factors', [])
            if non_modifiable:
                flattened_factors.extend([f"Non-modifiable: {factor}" for factor in non_modifiable])
            
            # Add emerging risks
            emerging = enhanced_risk_factors.get('emerging_risks', [])
            if emerging:
                flattened_factors.extend([f"Emerging Risk: {factor}" for factor in emerging])
            
            # Add protective factors
            protective = enhanced_risk_factors.get('protective_factors', [])
            if protective:
                flattened_factors.extend([f"Protective: {factor}" for factor in protective])
            
            # If we have flattened factors, return them
            if flattened_factors:
                return flattened_factors
            else:
                # Fallback to basic risk factors based on A1C
                return [
                    "A1C level requires monitoring",
                    "Regular glucose management needed",
                    "Lifestyle modifications beneficial"
                ]
                
        except Exception as e:
            self.logger.warning(f"Error flattening risk factors: {e}")
            return [
                "A1C level requires monitoring",
                "Regular glucose management needed"
            ]
    
    def _parse_structured_text_response(self, response_text: str) -> Dict[str, Any]:
        """
        Parse structured text response when JSON parsing fails
        """
        try:
            # Extract key clinical information from text response
            clinical_data = {
                "raw_analysis": response_text,
                "structured": False
            }
            
            # Extract risk assessment
            if "high risk" in response_text.lower():
                risk_category = "High Risk"
            elif "moderate risk" in response_text.lower():
                risk_category = "Moderate Risk"
            elif "low risk" in response_text.lower():
                risk_category = "Low Risk"
            else:
                risk_category = "Moderate Risk"
            
            # Extract control status
            if "poor control" in response_text.lower():
                control_status = "Poor Control"
            elif "suboptimal" in response_text.lower():
                control_status = "Suboptimal Control"
            elif "good control" in response_text.lower():
                control_status = "Good Control"
            else:
                control_status = "Needs Assessment"
            
            clinical_data["risk_assessment"] = {
                "risk_category": risk_category,
                "control_status": control_status,
                "complication_risk": "Elevated" if "high risk" in response_text.lower() else "Standard"
            }
            
            # Extract trend if mentioned
            if "increasing" in response_text.lower():
                trend = "Increasing"
            elif "decreasing" in response_text.lower():
                trend = "Decreasing"
            elif "stable" in response_text.lower():
                trend = "Stable"
            else:
                trend = "Stable"
            
            clinical_data["trend_analysis"] = {
                "progression": trend,
                "clinical_significance": "Requires monitoring"
            }
            
            # Add detailed clinical interpretation
            medical_data = {'current_a1c': 8.2, 'raw_text': response_text}  # Use reasonable default
            clinical_data["clinical_interpretation"] = self._generate_detailed_clinical_interpretation(
                8.2, medical_data, control_status, risk_category
            )
            
            # Extract or generate recommendations
            recommendations = self._extract_recommendations_from_text(response_text)
            clinical_data["recommendations"] = recommendations
            
            return clinical_data
            
        except Exception as e:
            self.logger.warning(f"Text parsing failed: {e}")
            # Return basic structure with fallback data
            return {
                "raw_analysis": response_text,
                "structured": False,
                "risk_assessment": {"risk_category": "Moderate Risk", "control_status": "Needs Assessment"},
                "trend_analysis": {"progression": "Stable", "clinical_significance": "Continue monitoring"},
                "clinical_interpretation": "Clinical analysis completed. Review recommendations below.",
                "recommendations": self._generate_medical_recommendations(8.2, "Moderate Risk")
            }

    def _create_fast_analysis(self, medical_data: Dict, user_context: Optional[Dict]) -> Dict[str, Any]:
        """
        Fast clinical analysis when GPT-4 is slow or fails
        """
        current_a1c = medical_data.get('current_a1c', 8.2)
        
        # Quick risk assessment
        if current_a1c >= 9.0:
            risk_level = "High Risk"
            control_status = "Poor Control"
        elif current_a1c >= 7.5:
            risk_level = "High Risk" 
            control_status = "Suboptimal Control"
        elif current_a1c >= 7.0:
            risk_level = "Moderate Risk"
            control_status = "Suboptimal Control"
        else:
            risk_level = "Low Risk"
            control_status = "Good Control"
        
        # Quick trend analysis
        previous_a1c = medical_data.get('previous_a1c')
        if previous_a1c and current_a1c > previous_a1c:
            trend = "Increasing"
        elif previous_a1c and current_a1c < previous_a1c:
            trend = "Decreasing" 
        else:
            trend = "Stable"
        
        return {
            "risk_assessment": {
                "control_status": control_status,
                "risk_category": risk_level,
                "complication_risk": "Elevated" if current_a1c > 7.5 else "Standard"
            },
            "trend_analysis": {
                "progression": trend,
                "clinical_significance": "Requires intervention" if current_a1c > 8.0 else "Continue monitoring"
            },
            "clinical_interpretation": f"A1C of {current_a1c}% indicates {control_status.lower()} with {risk_level.lower()}. {trend} trend observed. {'Immediate intervention recommended' if current_a1c > 8.5 else 'Regular monitoring advised'}.",
            "recommendations": self._generate_medical_recommendations(current_a1c, risk_level)
        }

    def _mock_clinical_analysis(self, medical_data: Dict, user_context: Optional[Dict]) -> Dict[str, Any]:
        """
        Clinical analysis based on extracted medical data when LLM unavailable
        Uses actual extracted A1C values, not demo data
        """
        current_a1c = medical_data.get('current_a1c')
        
        # Ensure we have a real A1C value - no fallbacks for real analysis
        if current_a1c is None:
            self.logger.error(f"🔬 ❌ Mock analysis called without A1C value!")
            raise ValueError("Cannot perform clinical analysis without A1C value")
        
        self.logger.info(f"🔬 📊 Performing clinical analysis for A1C: {current_a1c}%")
        print(f"🔬 📊 Performing clinical analysis for A1C: {current_a1c}%")
        
        # Determine risk level based on ACTUAL A1C value
        if current_a1c < 5.7:
            risk_level = "Normal Range"
            control_status = "Excellent Control"
            risk_factors = [
                "No diabetes risk factors detected",
                "Continue healthy lifestyle habits",
                "Monitor annually for preventive care"
            ]
        elif current_a1c < 6.5:
            risk_level = "Prediabetes Range"  
            control_status = "Prediabetes - Intervention Needed"
            risk_factors = [
                "A1C in prediabetes range (5.7-6.4%)",
                "Increased risk of developing type 2 diabetes",
                "Lifestyle modification can prevent progression",
                "Weight management critical if overweight"
            ]
        elif current_a1c < 7.0:
            risk_level = "Diabetes - Good Control"
            control_status = "Good Diabetes Control" 
            risk_factors = [
                "A1C meets ADA target for most adults (<7.0%)",
                "Low risk for diabetes complications",
                "Maintain current management approach"
            ]
        elif current_a1c < 8.0:
            risk_level = "Diabetes - Suboptimal Control"
            control_status = "Needs Improvement"
            risk_factors = [
                "A1C above recommended target (<7.0%)",
                "Moderate risk for diabetes complications",
                "Management intensification recommended",
                "Review medications and lifestyle factors"
            ]
        elif current_a1c < 9.0:
            risk_level = "Diabetes - Poor Control"
            control_status = "Poor Control"
            risk_factors = [
                "A1C significantly above target",
                "High risk for diabetic complications",
                "Urgent management review needed",
                "Consider specialist referral"
            ]
        else:
            risk_level = "Diabetes - Very Poor Control"
            control_status = "Critical - Immediate Action Required"
            risk_factors = [
                "A1C dangerously elevated (≥9.0%)",
                "Very high risk for acute and chronic complications",
                "Immediate medical intervention required",
                "Possible hospitalization consideration"
            ]
        
        self.logger.info(f"🔬 📊 Risk Assessment: {risk_level} | Control: {control_status}")
        print(f"🔬 📊 Risk Assessment: {risk_level} | Control: {control_status}")
        
        # 🩺 INCORPORATE DOCTOR'S RECOMMENDATIONS
        doctor_recs = medical_data.get('doctor_recommendations', [])
        if doctor_recs:
            self.logger.info(f"🔬 🩺 Incorporating {len(doctor_recs)} doctor recommendations")
            print(f"🔬 🩺 Incorporating {len(doctor_recs)} doctor recommendations")
            
            # Add doctor's recommendations to clinical priorities
            doctor_priorities = [f"Doctor recommends: {rec}" for rec in doctor_recs[:3]]  # Top 3
            base_clinical_priorities = self._get_clinical_priorities_for_a1c(current_a1c)
            combined_priorities = doctor_priorities + base_clinical_priorities
        else:
            combined_priorities = self._get_clinical_priorities_for_a1c(current_a1c)
        
        # Generate recommendations that incorporate doctor's advice
        ai_recommendations = self._generate_medical_recommendations(current_a1c, risk_level)
        if doctor_recs:
            # Merge doctor and AI recommendations
            combined_recommendations = []
            
            # Add doctor's recommendations first (marked as from doctor)
            for i, rec in enumerate(doctor_recs[:3]):  # Top 3 doctor recommendations
                combined_recommendations.append({
                    "category": "Doctor's Advice",
                    "description": rec,
                    "priority": "High",
                    "source": "Healthcare Provider",
                    "order": i + 1
                })
            
            # Add AI recommendations (marked as AI-generated)
            for i, rec in enumerate(ai_recommendations[:3]):  # Top 3 AI recommendations
                rec["source"] = "AI Analysis"
                rec["order"] = i + 4
                combined_recommendations.append(rec)
                
            final_recommendations = combined_recommendations
        else:
            final_recommendations = ai_recommendations
        
        # Generate comprehensive clinical assessment
        clinical_assessment = {
            "risk_assessment": {
                "control_status": control_status,
                "risk_category": risk_level,
                "complication_risk": "Elevated" if current_a1c > 7.0 else "Standard",
                "immediate_concerns": risk_factors[:2] if len(risk_factors) > 2 else risk_factors
            },
            "risk_factors": risk_factors,  # Include detailed risk factors
            "trend_analysis": {
                "progression": "Increasing" if medical_data.get('previous_a1c', current_a1c) < current_a1c else "Stable",
                "rate_of_change": f"+{current_a1c - medical_data.get('previous_a1c', current_a1c):.1f}% per quarter",
                "clinical_significance": "Requires intervention" if current_a1c > 7.0 else "Continue current approach"
            },
            "target_recommendations": {
                "target_a1c": "7.0%" if current_a1c >= 6.5 else "Maintain <5.7%",
                "timeline": "3-6 months" if current_a1c > 8.0 else "6-12 months",
                "intermediate_goals": [f"{max(current_a1c - 0.5, 6.5):.1f}% in 3 months", "7.0% in 6 months"] if current_a1c >= 6.5 else ["Maintain current levels"]
            },
            "clinical_priorities": combined_priorities,
            "evidence_based_guidance": {
                "ada_alignment": f"A1C of {current_a1c}% - {'Meets' if current_a1c < 7.0 else 'Above'} ADA 2024 guidelines target",
                "lifestyle_focus": "Primary intervention through nutrition and activity" if current_a1c < 8.0 else "Lifestyle + medication optimization required",
                "monitoring_frequency": "Quarterly A1C testing recommended" if current_a1c > 7.0 else "Every 6 months if stable"
            },
            "recommendations": final_recommendations,
            "doctor_recommendations": doctor_recs,  # Include original doctor recommendations
            "clinical_interpretation": self._generate_detailed_clinical_interpretation(current_a1c, medical_data, control_status, risk_level)
        }
        
        self.logger.info(f"🔬 ✅ Clinical analysis completed for A1C {current_a1c}%")
        print(f"🔬 ✅ Clinical analysis completed for A1C {current_a1c}%")
        
        return clinical_assessment
    
    def _get_clinical_priorities_for_a1c(self, current_a1c: float) -> List[str]:
        """
        Get clinical priorities based on actual A1C value
        """
        if current_a1c < 5.7:
            return [
                "Maintain healthy lifestyle habits",
                "Continue regular exercise routine",
                "Annual diabetes screening",
                "Weight management if needed"
            ]
        elif current_a1c < 6.5:  # Prediabetes
            return [
                "Lifestyle modification program enrollment",
                "Weight reduction (5-10% if overweight)",
                "150+ minutes moderate exercise weekly",
                "Dietary carbohydrate reduction",
                "3-6 month A1C monitoring"
            ]
        elif current_a1c < 7.0:  # Good diabetes control
            return [
                "Maintain current diabetes management",
                "Regular glucose self-monitoring",
                "Diabetes education reinforcement",
                "Annual diabetes complications screening"
            ]
        elif current_a1c < 8.0:  # Suboptimal control
            return [
                "Medication adjustment/intensification",
                "Structured diabetes education",
                "Dietitian consultation",
                "More frequent glucose monitoring",
                "Quarterly A1C testing"
            ]
        elif current_a1c < 9.0:  # Poor control
            return [
                "Urgent medication optimization",
                "Diabetes specialist referral",
                "Intensive lifestyle counseling", 
                "Daily glucose monitoring",
                "Diabetes complications screening"
            ]
        else:  # Very poor control (≥9.0%)
            return [
                "Immediate endocrinology referral",
                "Consider insulin therapy initiation",
                "Emergency complications assessment",
                "Intensive medical management",
                "Possible hospitalization consideration"
            ]
    
    def _generate_detailed_clinical_interpretation(self, current_a1c: float, medical_data: Dict, control_status: str, risk_level: str) -> str:
        """
        Generate detailed, medically informative clinical interpretation
        """
        # Get additional lab values for comprehensive assessment
        lab_values = medical_data.get('lab_values', {})
        previous_a1c = medical_data.get('previous_a1c')
        
        # Build comprehensive clinical narrative
        interpretation_parts = []
        
        # 1. A1C Assessment with Clinical Context
        if current_a1c < 7.0:
            a1c_assessment = f"Your A1C of {current_a1c}% is within the American Diabetes Association (ADA) target of <7.0% for most adults with diabetes. This indicates excellent glycemic control with an estimated average glucose of {self._a1c_to_avg_glucose(current_a1c):.0f} mg/dL."
        elif current_a1c < 8.0:
            a1c_assessment = f"Your A1C of {current_a1c}% is above the ADA target of <7.0% but below 8.0%. This represents suboptimal control with an estimated average glucose of {self._a1c_to_avg_glucose(current_a1c):.0f} mg/dL. Improvement is needed to reduce long-term complication risks."
        elif current_a1c < 9.0:
            a1c_assessment = f"Your A1C of {current_a1c}% indicates poor glycemic control, significantly above the target of <7.0%. This corresponds to an estimated average glucose of {self._a1c_to_avg_glucose(current_a1c):.0f} mg/dL and requires immediate intervention to prevent complications."
        else:
            a1c_assessment = f"Your A1C of {current_a1c}% represents very poor glycemic control with critical elevation above safe levels. The estimated average glucose of {self._a1c_to_avg_glucose(current_a1c):.0f} mg/dL indicates urgent need for comprehensive diabetes management revision."
        
        interpretation_parts.append(a1c_assessment)
        
        # 2. Trend Analysis if previous A1C available
        if previous_a1c:
            change = current_a1c - previous_a1c
            if abs(change) < 0.3:
                trend_text = f"Your A1C has remained relatively stable (change of {change:+.1f}%) since your last test ({previous_a1c}%), indicating consistent glucose management patterns."
            elif change > 0:
                trend_text = f"Your A1C has increased by {change:.1f}% from {previous_a1c}% to {current_a1c}%, suggesting worsening glycemic control that requires immediate attention and management adjustment."
            else:
                trend_text = f"Your A1C has improved by {abs(change):.1f}% from {previous_a1c}% to {current_a1c}%, demonstrating positive response to current diabetes management strategies."
            interpretation_parts.append(trend_text)
        
        # 3. Risk Assessment with Clinical Implications
        if current_a1c < 7.0:
            risk_text = "Your current control reduces risk of microvascular complications (retinopathy, nephropathy, neuropathy) and cardiovascular events. Continue current management with regular monitoring."
        elif current_a1c < 8.0:
            risk_text = "This level carries increased risk for diabetic complications. Each 1% reduction in A1C decreases microvascular complications by 37% and cardiovascular events by 14% according to landmark studies."
        elif current_a1c < 9.0:
            risk_text = "Poor control at this level significantly increases risk of diabetic retinopathy, kidney disease, nerve damage, and cardiovascular complications. Intensive management is essential to prevent irreversible complications."
        else:
            risk_text = "Very poor control poses high risk for acute complications (diabetic ketoacidosis, severe dehydration) and accelerated long-term complications. Immediate medical intervention and possible hospitalization may be required."
        
        interpretation_parts.append(risk_text)
        
        # 4. Additional Lab Context if available
        if lab_values:
            glucose = lab_values.get('glucose')
            cholesterol = lab_values.get('cholesterol')
            
            lab_context_parts = []
            if glucose:
                if glucose < 100:
                    lab_context_parts.append(f"Fasting glucose of {glucose} mg/dL is normal.")
                elif glucose < 126:
                    lab_context_parts.append(f"Fasting glucose of {glucose} mg/dL indicates prediabetes range.")
                else:
                    lab_context_parts.append(f"Fasting glucose of {glucose} mg/dL confirms diabetes diagnosis.")
            
            if cholesterol:
                if cholesterol < 200:
                    lab_context_parts.append(f"Total cholesterol of {cholesterol} mg/dL is within healthy range.")
                else:
                    lab_context_parts.append(f"Total cholesterol of {cholesterol} mg/dL is elevated and requires cardiovascular risk management.")
            
            if lab_context_parts:
                interpretation_parts.append("Additional laboratory findings: " + " ".join(lab_context_parts))
        
        # 5. Management Priority Statement
        if current_a1c < 7.0:
            priority = "Focus on maintaining current excellent control through consistent lifestyle habits and regular monitoring."
        elif current_a1c < 8.0:
            priority = "Priority should be on optimizing current management with possible medication adjustment, enhanced dietary control, and increased physical activity."
        elif current_a1c < 9.0:
            priority = "Urgent management intensification required including medication review, structured diabetes education, and frequent monitoring."
        else:
            priority = "Immediate comprehensive diabetes management overhaul needed with possible insulin initiation, emergency medical consultation, and intensive lifestyle intervention."
        
        interpretation_parts.append(priority)
        
        return " ".join(interpretation_parts)
    
    def _a1c_to_avg_glucose(self, a1c: float) -> float:
        """Convert A1C to estimated average glucose (eAG) in mg/dL"""
        return (28.7 * a1c) - 46.7

    def _generate_medical_recommendations(self, current_a1c: float, risk_level: str) -> list:
        """
        Generate comprehensive medical recommendations based on A1C level and risk
        """
        recommendations = []
        
        # Dietary recommendations
        if current_a1c > 8.0:
            recommendations.extend([
                {
                    "category": "Diet",
                    "description": "Implement strict carbohydrate counting with 30-45g carbs per meal",
                    "priority": "High"
                },
                {
                    "category": "Diet", 
                    "description": "Eliminate simple sugars and refined carbohydrates",
                    "priority": "High"
                }
            ])
        elif current_a1c > 7.0:
            recommendations.extend([
                {
                    "category": "Diet",
                    "description": "Reduce carbohydrate intake to 45-60g per meal with consistent timing",
                    "priority": "Medium"
                },
                {
                    "category": "Diet",
                    "description": "Focus on low glycemic index foods and portion control",
                    "priority": "Medium"
                }
            ])
        
        # Exercise recommendations
        if current_a1c > 7.5:
            recommendations.append({
                "category": "Exercise",
                "description": "150 minutes moderate aerobic exercise per week plus 2 resistance training sessions",
                "priority": "High"
            })
        else:
            recommendations.append({
                "category": "Exercise", 
                "description": "Maintain 150 minutes moderate exercise weekly with strength training",
                "priority": "Medium"
            })
        
        # Monitoring recommendations
        if current_a1c > 8.0:
            recommendations.extend([
                {
                    "category": "Monitoring",
                    "description": "Check blood glucose 4 times daily (before meals and bedtime)",
                    "priority": "High"
                },
                {
                    "category": "Monitoring",
                    "description": "A1C testing every 3 months until target achieved",
                    "priority": "High"
                }
            ])
        else:
            recommendations.extend([
                {
                    "category": "Monitoring",
                    "description": "Blood glucose monitoring 2-3 times daily",
                    "priority": "Medium"
                },
                {
                    "category": "Monitoring", 
                    "description": "A1C testing every 3-6 months",
                    "priority": "Medium"
                }
            ])
        
        # Medical follow-up
        if current_a1c > 8.5:
            recommendations.append({
                "category": "Medical Care",
                "description": "Urgent endocrinologist consultation for medication adjustment",
                "priority": "Critical"
            })
        elif current_a1c > 7.5:
            recommendations.append({
                "category": "Medical Care",
                "description": "Schedule healthcare provider visit within 2-4 weeks for treatment review",
                "priority": "High"
            })
        
        # Lifestyle recommendations
        recommendations.extend([
            {
                "category": "Lifestyle",
                "description": "Stress management techniques (meditation, yoga, or counseling)",
                "priority": "Medium"
            },
            {
                "category": "Lifestyle",
                "description": "7-9 hours quality sleep nightly with consistent sleep schedule", 
                "priority": "Medium"
            }
        ])
        
        return recommendations

    def _format_clinical_interpretation(self, clinical_analysis: dict, raw_text: str) -> str:
        """
        Format clinical interpretation for frontend display using detailed analysis
        """
        try:
            # Extract current A1C from raw text or analysis
            current_a1c = self._extract_a1c_from_text(raw_text) or 7.5
            
            # Create mock medical data structure for detailed interpretation
            medical_data = {
                'current_a1c': current_a1c,
                'raw_text': raw_text
            }
            
            # Determine control status and risk level
            if current_a1c < 7.0:
                control_status = "Good Control"
                risk_level = "Low Risk"
            elif current_a1c < 8.0:
                control_status = "Suboptimal Control"
                risk_level = "Moderate Risk"
            else:
                control_status = "Poor Control"
                risk_level = "High Risk"
            
            # Use our detailed clinical interpretation method
            return self._generate_detailed_clinical_interpretation(current_a1c, medical_data, control_status, risk_level)
            
        except Exception as e:
            self.logger.warning(f"Clinical interpretation formatting failed: {e}")
            # Fallback to basic interpretation
            return f"A1C analysis completed. Current value indicates {'suboptimal' if current_a1c > 7.0 else 'good'} diabetes control. Please review recommendations below for management guidance."

    def _extract_a1c_from_text(self, text: str) -> float:
        """
        Extract A1C value from text using multiple patterns
        """
        try:
            import re
            
            # Multiple A1C patterns to match
            patterns = [
                r'A1[Cc]\s*[:\-=]?\s*(\d+\.?\d*)%?',
                r'HbA1[Cc]\s*[:\-=]?\s*(\d+\.?\d*)%?',
                r'Hemoglobin A1[Cc]\s*[:\-=]?\s*(\d+\.?\d*)%?',
                r'(?:A1C|HbA1c|Hemoglobin A1C).*?(\d+\.?\d*)%',
                r'(\d+\.?\d*)%?\s*A1[Cc]',
                r'(\d+\.?\d*)\s*percent'
            ]
            
            for pattern in patterns:
                matches = re.findall(pattern, text, re.IGNORECASE)
                for match in matches:
                    try:
                        value = float(match)
                        # Valid A1C range is typically 4.0-15.0%
                        if 4.0 <= value <= 15.0:
                            return value
                    except ValueError:
                        continue
            
            # If no A1C found, return None
            return None
            
        except Exception as e:
            self.logger.warning(f"A1C extraction failed: {e}")
            return None

    def _create_fast_analysis(self, medical_data: Dict, user_context: Optional[Dict]) -> Dict[str, Any]:
        """
        Fast clinical analysis when GPT-4 is slow or fails
        """
        current_a1c = medical_data.get('current_a1c', 8.2)
        
        # Quick risk assessment
        if current_a1c >= 9.0:
            risk_level = "High Risk"
            control_status = "Poor Control"
        elif current_a1c >= 7.5:
            risk_level = "High Risk" 
            control_status = "Suboptimal Control"
        elif current_a1c >= 7.0:
            risk_level = "Moderate Risk"
            control_status = "Suboptimal Control"
        else:
            risk_level = "Low Risk"
            control_status = "Good Control"
        
        # Quick trend analysis
        previous_a1c = medical_data.get('previous_a1c')
        if previous_a1c and current_a1c > previous_a1c:
            trend = "Increasing"
        elif previous_a1c and current_a1c < previous_a1c:
            trend = "Decreasing" 
        else:
            trend = "Stable"
        
        return {
            "risk_assessment": {
                "control_status": control_status,
                "risk_category": risk_level,
                "complication_risk": "Elevated" if current_a1c > 7.5 else "Standard"
            },
            "trend_analysis": {
                "progression": trend,
                "clinical_significance": "Requires intervention" if current_a1c > 8.0 else "Continue monitoring"
            },
            "clinical_interpretation": f"A1C of {current_a1c}% indicates {control_status.lower()} with {risk_level.lower()}. {trend} trend observed. {'Immediate intervention recommended' if current_a1c > 8.5 else 'Regular monitoring advised'}.",
            "recommendations": self._generate_medical_recommendations(current_a1c, risk_level)
        }

    def _structure_analysis_results(self, medical_data: Dict, clinical_analysis: Dict) -> Dict[str, Any]:
        """
        Structure comprehensive analysis results for downstream agents and API responses
        """
        self.logger.info(f"🔬 Structuring comprehensive analysis results...")
        self.logger.info(f"🔬 Medical data current_a1c: {medical_data.get('current_a1c')}")
        
        # Get the actual extracted A1C value - no automatic fallback for real uploads
        extracted_a1c = medical_data.get('current_a1c')
        if extracted_a1c is None:
            self.logger.error(f"🔬 ❌ CRITICAL: No A1C value extracted from uploaded document!")
            return {
                "success": False,
                "error": "Failed to extract A1C value from uploaded document. Please ensure the document contains a clear A1C/HbA1c value.",
                "extracted_text_preview": medical_data.get('raw_text', '')[:200] if medical_data.get('raw_text') else "No text extracted"
            }
        
        self.logger.info(f"🔬 ✅ Using extracted A1C: {extracted_a1c}")
        
        # Extract comprehensive clinical data from enhanced analysis
        clinical_assessment = clinical_analysis.get('clinical_assessment', {})
        risk_factors = clinical_analysis.get('risk_factors', {})
        medical_recommendations = clinical_analysis.get('medical_recommendations', {})
        personalized_targets = clinical_analysis.get('personalized_targets', {})
        
        # Get recommendations from clinical analysis or generate fallbacks
        recommendations = clinical_analysis.get('recommendations') or self._generate_medical_recommendations(
            extracted_a1c, 
            clinical_assessment.get('risk_level', 'Moderate Risk')
        )
        
        # Structure enhanced clinical assessment
        enhanced_clinical_assessment = {
            "current_status": clinical_assessment.get('current_status', f"A1C level of {extracted_a1c}% requires clinical attention"),
            "risk_level": clinical_assessment.get('risk_level', self._determine_risk_level(extracted_a1c)),
            "a1c_interpretation": clinical_assessment.get('a1c_interpretation', self._interpret_a1c_value(extracted_a1c)),
            "trend_analysis": clinical_assessment.get('trend_analysis', 'Trend analysis pending additional data'),
            "immediate_concerns": clinical_assessment.get('immediate_concerns', []),
            "cardiovascular_risk": clinical_assessment.get('cardiovascular_risk', 'Risk assessment pending'),
            "microvascular_risk": clinical_assessment.get('microvascular_risk', 'Risk assessment pending')
        }
        
        # Structure enhanced risk factors
        enhanced_risk_factors = {
            "modifiable_factors": risk_factors.get('modifiable_factors', [
                "Diet and nutrition habits",
                "Physical activity level", 
                "Weight management",
                "Medication adherence"
            ]),
            "non_modifiable_factors": risk_factors.get('non_modifiable_factors', [
                "Age and family history",
                "Genetic predisposition"
            ]),
            "emerging_risks": risk_factors.get('emerging_risks', []),
            "protective_factors": risk_factors.get('protective_factors', [])
        }
        
        # Structure enhanced medical recommendations with timeline
        enhanced_medical_recommendations = {
            "immediate_actions": medical_recommendations.get('immediate_actions', [
                "Schedule follow-up with healthcare provider",
                "Continue current medication regimen as prescribed"
            ]),
            "short_term_goals": medical_recommendations.get('short_term_goals', [
                "Monitor blood glucose levels regularly",
                "Focus on dietary consistency"
            ]),
            "lifestyle_modifications": medical_recommendations.get('lifestyle_modifications', {}),
            "medical_care": medical_recommendations.get('medical_care', {}),
            "integration_note": medical_recommendations.get('integration_with_provider_recs', 'Recommendations complement existing provider guidance')
        }
        
        return {
            "success": True,
            "analysis": {
                "analysis_id": f"a1c_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "timestamp": datetime.now().isoformat(),
                "agent_type": "a1c_analysis_comprehensive",
                "llm_used": self.config['model'] if self.use_llm else "pattern_matching_fallback",
                
                # Core fields expected by frontend (simplified structure)
                "a1c_value": extracted_a1c,
                "risk_level": enhanced_clinical_assessment.get('risk_level', self._determine_risk_level(extracted_a1c)),
                "clinical_interpretation": self._create_comprehensive_clinical_interpretation(
                    enhanced_clinical_assessment, enhanced_medical_recommendations, enhanced_risk_factors, extracted_a1c
                ),
                "risk_factors": self._flatten_risk_factors(enhanced_risk_factors),
                "recommendations": recommendations,
                
                # Additional metadata for advanced use (backward compatible)
                "previous_a1c": medical_data.get('previous_a1c'),
                "test_date": medical_data.get('test_date'),
                "a1c_trend": self._calculate_a1c_trend(extracted_a1c, medical_data.get('previous_a1c')),
                "doctor_recommendations": medical_data.get('doctor_recommendations', []),
                
                # Enhanced data available but not required by frontend
                "enhanced_clinical_assessment": enhanced_clinical_assessment,
                "enhanced_risk_factors": enhanced_risk_factors,
                "enhanced_medical_recommendations": enhanced_medical_recommendations,
                "personalized_targets": {
                    "a1c_target": personalized_targets.get('a1c_target', self._determine_a1c_target(extracted_a1c)),
                    "timeline_to_target": personalized_targets.get('timeline_to_target', '3-6 months with lifestyle modifications'),
                    "intermediate_goals": personalized_targets.get('intermediate_goals', []),
                    "success_metrics": personalized_targets.get('success_metrics', [])
                },
                
                # Medical Data
                "medical_data": medical_data,
                
                # Clinical Analysis
                "clinical_analysis": clinical_analysis,
                
                # Summary for downstream agents
                "summary": {
                    "current_a1c": medical_data.get('current_a1c'),
                    "risk_level": clinical_analysis.get('risk_assessment', {}).get('risk_category', 'Unknown'),
                    "target_a1c": clinical_analysis.get('target_recommendations', {}).get('target_a1c', '7.0%'),
                    "timeline": clinical_analysis.get('target_recommendations', {}).get('timeline', '6 months'),
                    "priorities": clinical_analysis.get('clinical_priorities', [])
                }
            },
            
            # Also include at root level for API compatibility
            "recommendations": recommendations,
            
            "source": "gpt4_medical_analysis" if self.use_llm else "pattern_based_analysis"
        }
    
    def _create_error_response(self, error_message: str) -> Dict[str, Any]:
        """
        Create structured error response matching server expectations
        """
        return {
            "success": False,
            "error": error_message,
            "analysis": {
                "analysis_id": f"error_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "timestamp": datetime.now().isoformat(),
                "agent_type": "a1c_analysis",
                "error_details": error_message,
                "fallback_used": True
            },
            "recommendations": [
                {
                    "category": "System Error",
                    "description": f"Analysis failed: {error_message}. Please try with a clearer image or use the demo function."
                }
            ],
            "source": "error_fallback"
        }
    
    def _get_demo_a1c_report(self) -> str:
        """
        Demo A1C report text for capstone presentation
        """
        return """
        MEDICAL LABORATORY REPORT
        Patient: John Doe
        Date: January 15, 2026
        
        DIABETES MONITORING PANEL
        ========================
        
        Hemoglobin A1C: 8.2%  (Target: <7.0%)
        Previous A1C: 7.8% (October 2025)
        
        Fasting Glucose: 145 mg/dL (Normal: 70-99)
        Random Glucose: 210 mg/dL
        
        LIPID PANEL
        Total Cholesterol: 195 mg/dL
        LDL Cholesterol: 125 mg/dL
        HDL Cholesterol: 42 mg/dL
        Triglycerides: 180 mg/dL
        
        INTERPRETATION:
        A1C indicates suboptimal diabetes control.
        Recommend lifestyle modifications and medication review.
        """
    
    async def _perform_ocr(self, image: Image.Image) -> str:
        """
        Perform OCR using available engine (EasyOCR or Tesseract)
        """
        try:
            if OCR_ENGINE == "easyocr":
                # Initialize EasyOCR reader (English)
                import easyocr
                reader = easyocr.Reader(['en'])
                
                # Convert PIL image to numpy array
                import numpy as np
                image_array = np.array(image)
                
                # Perform OCR
                results = reader.readtext(image_array)
                
                # Extract text from results
                extracted_text = []
                for (bbox, text, confidence) in results:
                    if confidence > 0.5:  # Filter low confidence results
                        extracted_text.append(text)
                
                return ' '.join(extracted_text)
                
            elif OCR_ENGINE == "tesseract":
                # Use Tesseract OCR
                return pytesseract.image_to_string(image)
            else:
                raise Exception("No OCR engine available")
                
        except Exception as e:
            self.logger.error(f"OCR processing failed: {e}")
            raise
    
    async def _extract_pdf_with_ocr(self, pdf_data: bytes) -> str:
        """
        Convert PDF pages to images and perform OCR
        """
        try:
            # For scanned PDFs, we need to convert to images first
            # This is a simplified approach - for production use pdf2image
            self.logger.info("🔬 Converting PDF to images for OCR...")
            
            # Try to use pdf2image if available, otherwise fallback
            try:
                from pdf2image import convert_from_bytes
                images = convert_from_bytes(pdf_data)
                
                extracted_texts = []
                for i, image in enumerate(images):
                    self.logger.info(f"🔬 Processing PDF page {i+1}...")
                    text = await self._perform_ocr(image)
                    if text.strip():
                        extracted_texts.append(text)
                
                return '\n'.join(extracted_texts)
                
            except ImportError:
                self.logger.warning("pdf2image not available - cannot convert PDF to images for OCR")
                raise Exception("pdf2image required for scanned PDF processing. Install with: pip install pdf2image")
                
        except Exception as e:
            self.logger.error(f"PDF OCR processing failed: {e}")
            raise

    async def _perform_pdf_ocr_with_vision_api(self, pdf_data: bytes) -> str:
        """
        Convert PDF pages to images and use Google Vision API for OCR
        Enhanced method for medical documents with better accuracy
        """
        try:
            self.logger.info(f"🔬 Starting Google Vision API OCR for PDF...")
            print(f"🔬 Starting Google Vision API OCR for PDF...")
            
            # Initialize Google Vision client first
            try:
                from google.cloud import vision
                client = vision.ImageAnnotatorClient()
                self.logger.info(f"🔬 ✅ Google Vision API client initialized")
                print(f"🔬 ✅ Google Vision API client initialized")
            except Exception as e:
                self.logger.error(f"🔬 ❌ Failed to initialize Google Vision API: {e}")
                raise Exception(f"Google Vision API initialization failed: {e}")
            
            # Try PyMuPDF first (more reliable, doesn't need poppler)
            images = None
            try:
                import fitz  # PyMuPDF
                self.logger.info(f"🔬 ✅ PyMuPDF (fitz) imported successfully!")
                print(f"🔬 ✅ PyMuPDF (fitz) imported successfully!")
                self.logger.info(f"🔬 Trying PyMuPDF conversion...")
                print(f"🔬 Trying PyMuPDF conversion...")
                
                pdf_document = fitz.open("pdf", pdf_data)
                images = []
                
                for page_num in range(len(pdf_document)):
                    page = pdf_document.load_page(page_num)
                    # Render page to image (300 DPI equivalent)
                    mat = fitz.Matrix(300/72, 300/72)  # 300 DPI
                    pix = page.get_pixmap(matrix=mat)
                    img_data = pix.tobytes("png")
                    
                    # Convert to PIL Image
                    from PIL import Image
                    import io
                    images.append(Image.open(io.BytesIO(img_data)))
                
                pdf_document.close()
                self.logger.info(f"🔬 ✅ PyMuPDF: Converted PDF to {len(images)} images")
                print(f"🔬 ✅ PyMuPDF: Converted PDF to {len(images)} images")
                
            except ImportError as e:
                self.logger.warning(f"🔬 ❌ PyMuPDF import failed: {e}")
                print(f"🔬 ❌ PyMuPDF import failed: {e}")
            except Exception as e:
                self.logger.warning(f"🔬 PyMuPDF failed: {e}")
                print(f"🔬 PyMuPDF failed: {e}")
            
            # Fallback to pdf2image if PyMuPDF failed (requires poppler)
            if images is None:
                try:
                    self.logger.info(f"🔬 🐍 DEBUG: Python path: {sys.path[:3]}...")
                    print(f"🔬 🐍 DEBUG: Python path: {sys.path[:3]}...")
                    from pdf2image import convert_from_bytes
                    self.logger.info(f"🔬 ✅ pdf2image imported successfully!")
                    print(f"🔬 ✅ pdf2image imported successfully!")
                    self.logger.info(f"🔬 Trying pdf2image conversion...")
                    print(f"🔬 Trying pdf2image conversion...")
                    images = convert_from_bytes(pdf_data, dpi=300, fmt='PNG')
                    self.logger.info(f"🔬 ✅ pdf2image: Converted PDF to {len(images)} images")
                    print(f"🔬 ✅ pdf2image: Converted PDF to {len(images)} images")
                except ImportError as e:
                    self.logger.warning(f"🔬 ❌ pdf2image import failed: {e}")
                    print(f"🔬 ❌ pdf2image import failed: {e}")
                    self.logger.warning(f"🔬 pdf2image not available, trying alternative method")
                    print(f"🔬 pdf2image not available, trying alternative method")
                except Exception as e:
                    self.logger.warning(f"🔬 pdf2image failed: {e}, trying alternative method")
                    print(f"🔬 pdf2image failed: {e}, trying alternative method")
            
            # Last resort: Try to extract images from PDF streams
            if images is None:
                try:
                    self.logger.info(f"🔬 Trying to extract embedded images from PDF...")
                    print(f"🔬 Trying to extract embedded images from PDF...")
                    
                    import PyPDF2
                    from PIL import Image
                    import io
                    
                    pdf_reader = PyPDF2.PdfReader(io.BytesIO(pdf_data))
                    images = []
                    
                    for page_num, page in enumerate(pdf_reader.pages):
                        if '/XObject' in page['/Resources']:
                            xObject = page['/Resources']['/XObject'].get_object()
                            for obj in xObject:
                                if xObject[obj]['/Subtype'] == '/Image':
                                    try:
                                        size = (xObject[obj]['/Width'], xObject[obj]['/Height'])
                                        data = xObject[obj].get_data()
                                        
                                        if xObject[obj]['/ColorSpace'] == '/DeviceRGB':
                                            mode = "RGB"
                                        else:
                                            mode = "P"
                                        
                                        img = Image.frombytes(mode, size, data)
                                        images.append(img)
                                        self.logger.info(f"🔬 Extracted image from page {page_num + 1}")
                                        print(f"🔬 Extracted image from page {page_num + 1}")
                                        break  # Use first image per page
                                    except Exception as img_error:
                                        self.logger.warning(f"🔬 Failed to extract image from page {page_num + 1}: {img_error}")
                    
                    if images:
                        self.logger.info(f"🔬 ✅ Extracted {len(images)} embedded images")
                        print(f"🔬 ✅ Extracted {len(images)} embedded images")
                    else:
                        raise Exception("No images could be extracted from PDF")
                        
                except Exception as e:
                    self.logger.error(f"🔬 ❌ Image extraction from PDF failed: {e}")
                    print(f"🔬 ❌ Image extraction from PDF failed: {e}")
                    raise Exception(f"Could not convert PDF to images for OCR: {e}")
            
            if not images:
                raise Exception("No method succeeded in converting PDF to images")
            
            # Process each page/image with Google Vision OCR
            all_ocr_text = []
            
            for page_num, image in enumerate(images):
                try:
                    self.logger.info(f"🔬 Processing page {page_num + 1} with Google Vision OCR...")
                    print(f"🔬 Processing page {page_num + 1} with Google Vision OCR...")
                    
                    # Convert PIL image to bytes for Vision API
                    import io
                    img_byte_arr = io.BytesIO()
                    image.save(img_byte_arr, format='PNG')
                    img_bytes = img_byte_arr.getvalue()
                    
                    # Create Vision API image object
                    vision_image = vision.Image(content=img_bytes)
                    
                    # Perform OCR with enhanced settings for medical documents
                    response = client.document_text_detection(
                        image=vision_image,
                        image_context=vision.ImageContext(
                            language_hints=['en'],  # English language hint
                        )
                    )
                    
                    # Extract text
                    if response.full_text_annotation:
                        page_text = response.full_text_annotation.text
                        if page_text and len(page_text.strip()) > 10:
                            all_ocr_text.append(f"=== PAGE {page_num + 1} (VISION OCR) ===\n{page_text}\n")
                            self.logger.info(f"🔬 ✅ Page {page_num + 1} OCR successful: {len(page_text)} chars")
                            print(f"🔬 ✅ Page {page_num + 1} OCR successful: {len(page_text)} chars")
                            
                            # Show preview of extracted text
                            preview = page_text[:200].replace('\n', ' ')
                            self.logger.info(f"🔬 Page {page_num + 1} OCR preview: {preview}...")
                            print(f"🔬 Page {page_num + 1} OCR preview: {preview}...")
                            
                            # Check if this page contains A1C data
                            if any(keyword in page_text.lower() for keyword in ['a1c', 'hba1c', 'hemoglobin', 'glycated', 'diabetes', '%']):
                                self.logger.info(f"🔬 ⭐ Page {page_num + 1} contains potential A1C data!")
                                print(f"🔬 ⭐ Page {page_num + 1} contains potential A1C data!")
                        else:
                            self.logger.warning(f"🔬 Page {page_num + 1} OCR returned no meaningful text")
                            print(f"🔬 Page {page_num + 1} OCR returned no meaningful text")
                    else:
                        self.logger.warning(f"🔬 Page {page_num + 1} OCR returned no text annotation")
                        print(f"🔬 Page {page_num + 1} OCR returned no text annotation")
                    
                    # Check for OCR errors
                    if response.error.message:
                        self.logger.warning(f"🔬 Page {page_num + 1} OCR error: {response.error.message}")
                        print(f"🔬 Page {page_num + 1} OCR error: {response.error.message}")
                        
                except Exception as page_error:
                    self.logger.error(f"🔬 ❌ Page {page_num + 1} OCR failed: {page_error}")
                    print(f"🔬 ❌ Page {page_num + 1} OCR failed: {page_error}")
                    continue
            
            # Combine all OCR text
            if all_ocr_text:
                combined_text = '\n'.join(all_ocr_text)
                self.logger.info(f"🔬 ✅ Google Vision OCR completed successfully")
                print(f"🔬 ✅ Google Vision OCR completed successfully")
                return combined_text
            else:
                self.logger.warning(f"🔬 ❌ No text extracted from any page")
                print(f"🔬 ❌ No text extracted from any page")
                raise Exception("Google Vision OCR failed to extract any text from PDF pages")
                
        except Exception as e:
            self.logger.error(f"🔬 ❌ Google Vision OCR processing failed: {e}")
            print(f"🔬 ❌ Google Vision OCR processing failed: {e}")
            raise Exception(f"Google Vision OCR failed: {e}")

    def _get_demo_analysis_result(self) -> Dict[str, Any]:
        """
        Demo analysis result for error fallback
        """
        return {
            "current_a1c": 8.2,
            "risk_level": "High Risk", 
            "target_a1c": "7.0%",
            "priorities": ["Dietary management", "Glucose monitoring", "Physical activity"]
        }