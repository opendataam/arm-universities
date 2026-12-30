"""State contracts with universities, from the extract of the interactive budget made by the collector `egov`."""

from .common import name_key

CONTRACT = ("budget_year", "contract_number", "contract_group_id", "reference_number", "contract_value", "paid_value", "advance_value",
            "paid_advance_value", "start_date", "end_date", "snapshot_date", "beneficiary_name_hy")
PURPOSE = ("group_code", "subgroup_code", "class_code", "program_code", "group_name_hy", "group_name_en", "group_name_ru",
           "ministry_name_hy", "ministry_name_en", "ministry_name_ru", "item_code", "item_name_hy", "item_name_en", "item_name_ru")
FIELDS = {"budget_year": "page_year", "beneficiary_name_hy": "name_source", "contract_value": "contract_amd", "paid_value": "paid_amd",
          "advance_value": "advance_amd", "paid_advance_value": "paid_advance_amd"}


def wanted(name: str | None, universities: dict) -> bool:
    """A contractor known as a university, or any other one that calls itself a university. Nobody else is stored."""
    key = name_key(name or "")
    return key in universities or "համալս" in key


def parse(data: list[dict], universities: dict) -> list[dict]:
    """The names are compared by their letters: `universities` holds the keys of the names of aliases.csv."""
    result = []
    for contract in data:
        record = {FIELDS.get(field, field): value for field, value in contract.items()}
        result.append({**record, "university_id": universities.get(name_key(record["name_source"]))})
    return result
