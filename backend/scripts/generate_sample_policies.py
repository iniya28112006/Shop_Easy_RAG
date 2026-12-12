"""Generate realistic demonstration PDF and DOCX policy documents for ShopEasy."""

from pathlib import Path
from docx import Document
from fpdf import FPDF

POLICIES_DIR = Path(__file__).resolve().parents[1] / "data" / "policies"
POLICIES_DIR.mkdir(parents=True, exist_ok=True)


def _create_pdf(filename: str, title: str, pages: list[list[tuple[str, str]]]) -> None:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)

    for page_idx, sections in enumerate(pages, start=1):
        pdf.add_page()
        if page_idx == 1:
            pdf.set_font("Helvetica", "B", 16)
            pdf.set_x(pdf.l_margin)
            pdf.multi_cell(pdf.epw, 9, title)
            pdf.ln(2)
            pdf.set_font("Helvetica", "I", 10)
            pdf.set_x(pdf.l_margin)
            pdf.multi_cell(
                pdf.epw,
                6,
                "DEMONSTRATION POLICY: This is a sample demonstration policy created for testing the ShopEasy RAG Chatbot, not an actual company policy.",
            )
            pdf.ln(4)

        for heading, body in sections:
            pdf.set_font("Helvetica", "B", 12)
            pdf.set_x(pdf.l_margin)
            pdf.multi_cell(pdf.epw, 7, heading)
            pdf.set_font("Helvetica", "", 10.5)
            pdf.set_x(pdf.l_margin)
            pdf.multi_cell(pdf.epw, 6, body)
            pdf.ln(3)

    pdf.output(str(POLICIES_DIR / filename))


def _create_docx(filename: str, title: str, sections: list[tuple[str, str]]) -> None:
    doc = Document()
    doc.add_heading(title, level=0)
    notice = doc.add_paragraph(
        "DEMONSTRATION POLICY: This is a sample demonstration policy created for testing "
        "the ShopEasy RAG Chatbot, not an actual company policy."
    )
    notice.runs[0].italic = True

    for heading, body in sections:
        doc.add_heading(heading, level=1)
        for para in body.strip().split("\n\n"):
            doc.add_paragraph(para.strip())

    doc.save(str(POLICIES_DIR / filename))


def main() -> None:
    # 1. Refund Policy (PDF, 2 pages)
    _create_pdf(
        "01_Refund_Policy.pdf",
        "ShopEasy Refund Policy (Demonstration Policy)",
        pages=[
            [
                (
                    "1. Refund Eligibility and Refund Period",
                    "ShopEasy offers a 30-day refund period from the date of delivery for most physical products, "
                    "and a 15-day refund period for consumer electronics, smartphones, and home appliances. "
                    "To be eligible for a refund, the item must be returned in unused condition with original packaging, "
                    "price tags, manuals, and all included accessories.",
                ),
                (
                    "2. Refund Processing Timeline",
                    "Once a returned item passes our warehouse quality inspection, refunds are processed within 5 to 7 business days "
                    "to the customer's original payment method (credit card, debit card, UPI, or net banking). "
                    "Customers who choose ShopEasy Wallet credit receive their refund within 24 to 48 hours of inspection approval.",
                ),
            ],
            [
                (
                    "3. Cash on Delivery (COD) Refunds",
                    "For orders paid via Cash on Delivery, refunds are issued either to the customer's ShopEasy Wallet within 24 hours "
                    "or via NEFT/bank transfer to a verified bank account within 5 to 7 business days.",
                ),
                (
                    "4. Partial Refunds and Non-Refundable Items",
                    "Partial refunds may be granted if a returned item shows signs of minor use or is missing non-essential packaging. "
                    "The following items are non-refundable unless received damaged or defective: perishable groceries, opened personal hygiene products, "
                    "digital gift cards, downloadable software licenses, and customized or engraved items.",
                ),
            ],
        ],
    )

    # 2. Return and Replacement Policy (DOCX)
    _create_docx(
        "02_Return_and_Replacement_Policy.docx",
        "ShopEasy Return and Replacement Policy (Demonstration Policy)",
        sections=[
            (
                "1. General Return Window",
                "Customers may initiate a return or replacement request within 30 days of delivery for fashion, home goods, and books, "
                "and within 15 days of delivery for electronics and small appliances.",
            ),
            (
                "2. Damaged, Defective, or Incorrect Products",
                "Yes, customers can return a damaged, defective, or incorrect product. If your order arrives damaged in transit, "
                "physically broken, or missing parts, you must report the issue within 48 hours of delivery through the 'My Orders' portal "
                "and upload clear photos of the damaged item and shipping label.\n\n"
                "ShopEasy provides free reverse pickup for all verified damaged or defective items and offers either a free replacement "
                "or a 100% full refund, including any original shipping charges.",
            ),
            (
                "3. Return Condition Requirements",
                "For non-damaged voluntary returns (such as size mismatch or change of mind), the product must be unused, unwashed, "
                "free of scratches, and packed in its original brand box with all accessories, warranty cards, and serial-number barcodes intact.",
            ),
            (
                "4. Non-Returnable Categories",
                "Innerwear, cosmetics once unsealed, perishable food items, and custom-tailored items cannot be returned unless they arrive damaged or wrong.",
            ),
        ],
    )

    # 3. Delivery and Shipping Policy (PDF, 2 pages)
    _create_pdf(
        "03_Delivery_and_Shipping_Policy.pdf",
        "ShopEasy Delivery and Shipping Policy (Demonstration Policy)",
        pages=[
            [
                (
                    "1. Standard and Express Delivery Timelines",
                    "Standard Delivery takes 3 to 5 business days across all serviceable domestic pin codes. "
                    "Express Delivery takes 1 to 2 business days in major metropolitan cities. "
                    "Same-Day Delivery is available for eligible items ordered before 12:00 PM local time in select metro zones.",
                ),
                (
                    "2. Shipping Charges",
                    "Standard Delivery is free on orders of $35 or more. For orders under $35, a flat Standard Shipping fee of $4.99 applies. "
                    "Express Delivery costs $9.99 per order, and Same-Day Delivery costs $14.99 per order.",
                ),
            ],
            [
                (
                    "3. Order Processing and Tracking",
                    "In-stock orders are dispatched within 24 hours (excluding Sundays and public holidays). "
                    "Once shipped, customers receive a tracking link via email and SMS.",
                ),
                (
                    "4. Failed Delivery Attempts and Address Changes",
                    "Our courier partner makes up to 3 delivery attempts over consecutive business days. "
                    "If all 3 attempts fail because the recipient is unavailable, the package is returned to our warehouse and a refund is initiated for prepaid orders. "
                    "Delivery addresses can only be modified before the order status changes to 'Shipped'.",
                ),
            ],
        ],
    )

    # 4. Warranty Policy (DOCX)
    _create_docx(
        "05_Warranty_Policy.docx",
        "ShopEasy Warranty Policy (Demonstration Policy)",
        sections=[
            (
                "1. Standard Warranty Period",
                "Electronics, laptops, smartphones, and home appliances sold by ShopEasy carry a standard 1-year (12-month) limited warranty "
                "from the date of delivery. Electronic accessories, chargers, cables, and wearables carry a 6-month limited warranty.",
            ),
            (
                "2. What the Warranty Covers",
                "The ShopEasy limited warranty covers manufacturing defects, internal hardware failures, and component malfunctions occurring under normal household use. "
                "Eligible products will be repaired free of charge, or replaced with an identical or equivalent model if repair is not feasible.",
            ),
            (
                "3. Warranty Exclusions",
                "The warranty does not cover physical breakage caused by drops or impact, liquid or water damage, damage from power surges, "
                "unauthorized third-party repairs, tampered serial numbers, normal wear and tear, or consumable parts such as batteries after 6 months.",
            ),
            (
                "4. How to Claim Warranty Service",
                "To file a warranty claim, visit 'My Orders' -> 'Request Warranty Support', upload your ShopEasy invoice and a brief description of the defect. "
                "Our support team validates warranty eligibility within 2 business days and schedules either an authorized service-center visit or doorstep pickup.",
            ),
        ],
    )

    print("Sample PDF and DOCX policies generated successfully in:", POLICIES_DIR)


if __name__ == "__main__":
    main()
