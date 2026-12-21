"""Country names and the country groups the checks refer to."""

EU27 = [
    "AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR",
    "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL", "PT", "RO", "SK",
    "SI", "ES", "SE",
]

GROUPS = {
    # EU member states
    "EU": EU27,
    # The set DGFT names in the rice inspection notification: EU member states,
    # the United Kingdom, Iceland, Liechtenstein, Norway and Switzerland.
    "RICE_INSPECTION": EU27 + ["GB", "IS", "LI", "NO", "CH"],
}

NAMES = {
    "AE": "United Arab Emirates", "AF": "Afghanistan", "AL": "Albania",
    "AR": "Argentina", "AT": "Austria", "AU": "Australia", "AZ": "Azerbaijan",
    "BD": "Bangladesh", "BE": "Belgium", "BG": "Bulgaria", "BH": "Bahrain",
    "BR": "Brazil", "BT": "Bhutan", "CA": "Canada", "CH": "Switzerland",
    "CL": "Chile", "CN": "China", "CO": "Colombia", "CY": "Cyprus",
    "CZ": "Czechia", "DE": "Germany", "DK": "Denmark", "DZ": "Algeria",
    "EC": "Ecuador", "EE": "Estonia", "EG": "Egypt", "ES": "Spain",
    "ET": "Ethiopia", "FI": "Finland", "FR": "France", "GB": "United Kingdom",
    "GE": "Georgia", "GH": "Ghana", "GR": "Greece", "HK": "Hong Kong",
    "HR": "Croatia", "HU": "Hungary", "ID": "Indonesia", "IE": "Ireland",
    "IL": "Israel", "IN": "India", "IQ": "Iraq", "IR": "Iran", "IS": "Iceland",
    "IT": "Italy", "JO": "Jordan", "JP": "Japan", "KE": "Kenya",
    "KH": "Cambodia", "KR": "South Korea", "KW": "Kuwait", "KZ": "Kazakhstan",
    "LI": "Liechtenstein", "LK": "Sri Lanka", "LT": "Lithuania",
    "LU": "Luxembourg", "LV": "Latvia", "MA": "Morocco", "MT": "Malta",
    "MU": "Mauritius", "MV": "Maldives", "MX": "Mexico", "MY": "Malaysia",
    "MZ": "Mozambique", "NG": "Nigeria", "NL": "Netherlands", "NO": "Norway",
    "NP": "Nepal", "NZ": "New Zealand", "OM": "Oman", "PE": "Peru",
    "PH": "Philippines", "PK": "Pakistan", "PL": "Poland", "PT": "Portugal",
    "QA": "Qatar", "RO": "Romania", "RS": "Serbia", "RU": "Russia",
    "SA": "Saudi Arabia", "SE": "Sweden", "SG": "Singapore", "SI": "Slovenia",
    "SK": "Slovakia", "SN": "Senegal", "SO": "Somalia", "TH": "Thailand",
    "TN": "Tunisia", "TR": "Turkey", "TW": "Taiwan", "TZ": "Tanzania",
    "UA": "Ukraine", "US": "United States", "UZ": "Uzbekistan",
    "VN": "Vietnam", "YE": "Yemen", "ZA": "South Africa",
}

# Name -> ISO2, for people who type a country instead of a code.
BY_NAME = {name.lower(): code for code, name in NAMES.items()}
BY_NAME.update({
    "usa": "US", "us": "US", "america": "US", "united states of america": "US",
    "uk": "GB", "great britain": "GB", "england": "GB", "uae": "AE",
    "holland": "NL", "korea": "KR", "south korea": "KR", "russia": "RU",
    "turkey": "TR", "turkiye": "TR", "czech republic": "CZ",
    "u.a.e.": "AE", "united arab emirates": "AE",
})


def resolve(value):
    """Return an ISO-3166 alpha-2 code from 'DE', 'de', 'Germany' or 'germany'."""
    if not value:
        raise ValueError("no destination given")
    v = value.strip()
    if len(v) == 2 and v.upper() in NAMES:
        return v.upper()
    hit = BY_NAME.get(v.lower())
    if hit:
        return hit
    raise ValueError(
        f"unknown destination {value!r}: pass a two-letter ISO code (DE, US, AE) "
        f"or a country name in English"
    )


def name(code):
    return NAMES.get(code, code)


def groups_for(code):
    return [g for g, members in GROUPS.items() if code in members]


def expand(token):
    """A country token in the check data is either an ISO2 code or a group name."""
    if token == "all":
        return None
    if token in GROUPS:
        return set(GROUPS[token])
    return {token}
