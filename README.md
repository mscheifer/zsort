# zsort
An auto-formatter for large Python literals

Opt in by putting a ``# zsort`` comment on the same line as the opening brace:

Input:

    CONFIG = {  # zsort
        **mod,
        **base,
        "b": 1,  # trailing comments travel with their entry
        # so do comment lines directly above an entry
        "a": 2,
    }

Output:

    CONFIG = {  # zsort
        # so do comment lines directly above an entry
        "a": 2,
        "b": 1,  # trailing comments travel with their entry
        **base,
        **mod,
    }

Only dict literals carrying the marker comment are touched; nested dicts need their own marker.

Entries are sorted by the source text of their key. Spread elements are sorted and placed at the end.
