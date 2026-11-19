def collaborative_status(readiness):
    return {'active':False,'reason':'unavailable: insufficient genuine user-item interactions' if not readiness['collaborative_available'] else 'not enabled: interaction-to-catalog mapping requires verified service identifiers'}
