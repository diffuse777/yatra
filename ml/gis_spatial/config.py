DEFAULT_CONFIG = {'dbscan_epsilon_km': 5.0, 'dbscan_min_samples': 2, 'coverage_radius_km': 2.0}

def validate_config(value=None):
    config = dict(DEFAULT_CONFIG); config.update(value or {})
    if not 0.1 <= float(config['dbscan_epsilon_km']) <= 100: raise ValueError('DBSCAN distance must be between 0.1 and 100 km.')
    if not 1 <= int(config['dbscan_min_samples']) <= 100: raise ValueError('DBSCAN minimum samples must be between 1 and 100.')
    if not 0.1 <= float(config['coverage_radius_km']) <= 100: raise ValueError('Coverage radius must be between 0.1 and 100 km.')
    return {'dbscan_epsilon_km':float(config['dbscan_epsilon_km']), 'dbscan_min_samples':int(config['dbscan_min_samples']), 'coverage_radius_km':float(config['coverage_radius_km'])}
