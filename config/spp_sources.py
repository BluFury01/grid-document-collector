
# SPP source folder configuration
# Based on Appendix A of the collection brief, 20 November 2026.

SPP_SOURCES = [
    {"id": "18275", "name": "Economic Studies Working Group"},
    {"id": "18343", "name": "Transmission Working Group"},
    {"id": "18208", "name": "Project Cost Working Group"},
    {"id": "79866", "name": "Detailed Project Proposals"},
    {"id": "31491", "name": "ITP Postings"},
    {"id": "18371", "name": "Transmission Planning"},
    {"id": "297511", "name": "Consolidated Planning Process Task Force"},
    {"id": "468004", "name": "SPP Planning Criteria"},
    {"id": "18251", "name": "RRR for Billing Documents"},
    {"id": "18290", "name": "Cost Allocation Working Group"},
    {"id": "552359", "name": "Cost Control and Allocation Review"},
    {"id": "18233", "name": "Regional Allocation Review Task Force"},
    {"id": "18330", "name": "Regional State Committee"},
    {"id": "76414", "name": "Supply Adequacy Working Group"},
    {"id": "367648", "name": "Resource and Energy Adequacy Leadership Team"},
    {"id": "382988", "name": "REAL Resource Adequacy Subgroup"},
    {"id": "86112", "name": "Resource Adequacy"},
    {"id": "18317", "name": "Market Working Group"},
    {"id": "18372", "name": "Tariff Studies"},
    {"id": "253995", "name": "Order 2222 Task Force"},
    {"id": "258214", "name": "Generation Interconnection Advisory Group"},
    {"id": "208281", "name": "Generator Interconnection"},
    {"id": "18318", "name": "Markets and Operations Policy Committee"},
    {"id": "18353", "name": "Board of Directors Members Committee"},
    {"id": "18331", "name": "Regional Tariff Working Group"},
    {"id": "28645", "name": "Planning Studies"},
    {"id": "18268", "name": "Interregional Coordination"},
    {"id": "472252", "name": "SPP OATT Business Practices"},
    {"id": "472460", "name": "SPP MOPC Revision Request Process"},
    {"id": "376267", "name": "Reports"},
    {"id": "18367", "name": "The Org Report"},
]

# Governance and administration folders listed in Appendix A.
SPP_GOVERNANCE_FOLDER_IDS = [
    "18359", "18345", "18405", "18348", "18356",
    "18319", "252257", "18303", "534807", "296344",
    "296339", "255316", "255317", "171744", "18274",
    "171745", "283204", "206879", "255239",
]

SPP_SOURCES.extend(
    {
        "id": folder_id,
        "name": f"Governance and Administration ({folder_id})",
    }
    for folder_id in SPP_GOVERNANCE_FOLDER_IDS
)

# Optional folder 202392 is deliberately excluded.
# Tariff Studies (18372) has special collection rules.
SPP_SPECIAL_RULES = {
    "18372": {
        "direct_file_prefix": "DPA-",
        "allowed_subfolders": {
            "19118": "ATSS Backlog Clearing Process",
            "19480": "ATSS Documents",
        },
    }
}
