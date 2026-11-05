"""Decode the mastery and four quick bindings shared by live reads and the schema-16 upgrade."""
import json

from scriptfall.persistence import PersistenceError


def unique_json_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError('Duplicate saved JSON key')
    return result


def read_skill_build(source):
    if source is None:
        return None
    build = json.loads(source, object_pairs_hook=unique_json_object)
    required = {'points', 'ranks', 'slots'}
    if (not isinstance(build, dict) or set(build) not in (required, required | {'talents'})
            or type(build['points']) is not int or not isinstance(build['ranks'], dict) or not build['ranks']
            or not isinstance(build['slots'], list) or len(build['slots']) != 4
            or not isinstance(build.get('talents', {}), dict)):
        raise PersistenceError('Invalid saved skill build')
    return build
