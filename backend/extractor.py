"""
Structured Data Extractor Module
Extracts shipment data from logistics documents via OpenRouter
"""
import json
from typing import Optional

from openai import OpenAI

from .config import get_settings
from .models import ShipmentData


class StructuredExtractor:
    """Extracts structured shipment data from logistics documents"""
    
    def __init__(self):
        self.settings = get_settings()
        
        # Initialize OpenAI client with OpenRouter endpoint
        self.openai_client = OpenAI(
            api_key=self.settings.openrouter_api_key,
            base_url=self.settings.openrouter_base_url
        )
    
    def extract(self, document_text: str) -> ShipmentData:
        """
        Extract structured shipment data from document text
        
        Returns:
            ShipmentData with extracted fields (null for missing data)
        """
        system_prompt = """You are a logistics document data extractor. Your task is to extract specific shipment information from the provided document text.

IMPORTANT RULES:
1. Extract ONLY the information that is explicitly stated in the document
2. Return null for any field that is not clearly present in the document
3. Do NOT guess or infer values
4. For dates/times, use ISO 8601 format (YYYY-MM-DDTHH:MM:SS) if possible
5. For rates, extract the numeric value only
6. Be precise with names, addresses, and identifiers

You must respond with a valid JSON object containing these fields:
- shipment_id: Load/Shipment/Order ID or number
- shipper: Shipper/Origin name and address
- consignee: Consignee/Destination name and address
- pickup_datetime: Pickup/Collection date and time
- delivery_datetime: Delivery/Drop-off date and time
- equipment_type: Equipment type (e.g., Dry Van, Reefer, Flatbed)
- mode: Transport mode (e.g., FTL, LTL, Intermodal)
- rate: Rate/Total amount as a number
- currency: Currency code (e.g., USD, EUR)
- weight: Weight with unit (e.g., "45,000 lbs")
- carrier_name: Carrier/Trucking company name"""

        user_prompt = f"""Extract shipment data from this logistics document:

---
{document_text[:8000]}
---

Respond with ONLY a valid JSON object. Use null for missing fields."""

        try:
            response = self.openai_client.chat.completions.create(
                model=self.settings.generation_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.0,  # Zero temperature for deterministic extraction
                max_tokens=1000,
                response_format={"type": "json_object"}
            )
            
            content = response.choices[0].message.content
            data = json.loads(content)
            
            # Map to ShipmentData model
            return ShipmentData(
                shipment_id=self._clean_value(data.get("shipment_id")),
                shipper=self._clean_value(data.get("shipper")),
                consignee=self._clean_value(data.get("consignee")),
                pickup_datetime=self._clean_value(data.get("pickup_datetime")),
                delivery_datetime=self._clean_value(data.get("delivery_datetime")),
                equipment_type=self._clean_value(data.get("equipment_type")),
                mode=self._clean_value(data.get("mode")),
                rate=self._parse_rate(data.get("rate")),
                currency=self._clean_value(data.get("currency")),
                weight=self._clean_value(data.get("weight")),
                carrier_name=self._clean_value(data.get("carrier_name"))
            )
            
        except json.JSONDecodeError:
            # Return empty shipment data if JSON parsing fails
            return ShipmentData()
        except Exception as e:
            # Log error and return empty data
            print(f"Extraction error: {str(e)}")
            return ShipmentData()
    
    def _clean_value(self, value) -> Optional[str]:
        """Clean and validate a string value"""
        if value is None:
            return None
        if isinstance(value, str):
            cleaned = value.strip()
            if cleaned.lower() in ["null", "none", "n/a", "", "unknown"]:
                return None
            return cleaned
        return str(value)
    
    def _parse_rate(self, value) -> Optional[float]:
        """Parse rate value to float"""
        if value is None:
            return None
        
        try:
            if isinstance(value, (int, float)):
                return float(value)
            if isinstance(value, str):
                # Remove currency symbols and commas
                cleaned = value.replace("$", "").replace(",", "").replace(" ", "").strip()
                if cleaned.lower() in ["null", "none", "n/a", ""]:
                    return None
                return float(cleaned)
        except (ValueError, TypeError):
            return None
        
        return None
