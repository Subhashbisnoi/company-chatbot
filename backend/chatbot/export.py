"""Chat export functionality - export conversations as text, JSON, or PDF."""

import json
from io import BytesIO
from datetime import datetime
from typing import List, Literal
from langchain_core.messages import HumanMessage, AIMessage

# Optional PDF support
try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib.units import inch
    HAS_PDF = True
except ImportError:
    HAS_PDF = False


def export_to_text(messages: List, session_id: str) -> str:
    """
    Export conversation to plain text format.
    
    Args:
        messages: List of LangChain messages
        session_id: Session identifier
        
    Returns:
        Text string of the conversation
    """
    lines = [
        "=" * 60,
        "1Buy.AI Chat Export",
        f"Session: {session_id}",
        f"Exported: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "=" * 60,
        ""
    ]
    
    for msg in messages:
        role = "You" if isinstance(msg, HumanMessage) else "1Buy.AI"
        lines.append(f"[{role}]")
        lines.append(msg.content)
        lines.append("")
    
    lines.append("=" * 60)
    lines.append("Powered by 1Buy.AI - The Operating System for Electronics Procurement")
    
    return "\n".join(lines)


def export_to_json(messages: List, session_id: str) -> str:
    """
    Export conversation to JSON format.
    
    Args:
        messages: List of LangChain messages
        session_id: Session identifier
        
    Returns:
        JSON string of the conversation
    """
    data = {
        "session_id": session_id,
        "exported_at": datetime.now().isoformat(),
        "platform": "1Buy.AI Chatbot",
        "messages": [
            {
                "role": "user" if isinstance(msg, HumanMessage) else "assistant",
                "content": msg.content
            }
            for msg in messages
        ]
    }
    
    return json.dumps(data, indent=2)


def export_to_pdf(messages: List, session_id: str) -> bytes:
    """
    Export conversation to PDF format.
    
    Args:
        messages: List of LangChain messages
        session_id: Session identifier
        
    Returns:
        PDF bytes
    """
    if not HAS_PDF:
        raise ImportError("PDF export requires reportlab. Install with: pip install reportlab")
    
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=0.5*inch, bottomMargin=0.5*inch)
    
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        textColor=colors.HexColor('#1a2b4a'),
        spaceAfter=20
    )
    
    user_style = ParagraphStyle(
        'UserMessage',
        parent=styles['Normal'],
        fontSize=11,
        textColor=colors.HexColor('#1a2b4a'),
        leftIndent=20,
        spaceBefore=10,
        spaceAfter=5
    )
    
    assistant_style = ParagraphStyle(
        'AssistantMessage',
        parent=styles['Normal'],
        fontSize=11,
        textColor=colors.HexColor('#374151'),
        leftIndent=20,
        spaceBefore=10,
        spaceAfter=5
    )
    
    role_style = ParagraphStyle(
        'RoleLabel',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#6b7280'),
        fontName='Helvetica-Bold'
    )
    
    # Build document content
    content = []
    
    # Title
    content.append(Paragraph("1Buy.AI Chat Export", title_style))
    content.append(Paragraph(
        f"Session: {session_id[:8]}... | Exported: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        styles['Normal']
    ))
    content.append(Spacer(1, 20))
    
    # Messages
    for msg in messages:
        is_user = isinstance(msg, HumanMessage)
        role_label = "You" if is_user else "1Buy.AI"
        style = user_style if is_user else assistant_style
        
        content.append(Paragraph(role_label, role_style))
        
        # Clean content for PDF (escape special chars)
        clean_content = msg.content.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        clean_content = clean_content.replace('\n', '<br/>')
        
        content.append(Paragraph(clean_content, style))
        content.append(Spacer(1, 10))
    
    # Footer
    content.append(Spacer(1, 30))
    content.append(Paragraph(
        "Powered by 1Buy.AI - The Operating System for Electronics Procurement",
        styles['Italic']
    ))
    
    doc.build(content)
    return buffer.getvalue()


def export_conversation(
    messages: List,
    session_id: str,
    format: Literal["text", "json", "pdf"] = "text"
) -> tuple[bytes, str, str]:
    """
    Export conversation in specified format.
    
    Args:
        messages: List of LangChain messages
        session_id: Session identifier
        format: Export format (text, json, pdf)
        
    Returns:
        Tuple of (content_bytes, content_type, filename)
    """
    if format == "json":
        content = export_to_json(messages, session_id)
        return content.encode('utf-8'), "application/json", f"chat_{session_id[:8]}.json"
    
    elif format == "pdf":
        content = export_to_pdf(messages, session_id)
        return content, "application/pdf", f"chat_{session_id[:8]}.pdf"
    
    else:  # text
        content = export_to_text(messages, session_id)
        return content.encode('utf-8'), "text/plain", f"chat_{session_id[:8]}.txt"
