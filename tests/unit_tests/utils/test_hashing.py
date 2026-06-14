# Licensed to the Apache Software Foundation (ASF) under one
# or more contributor license agreements.  See the NOTICE file
# distributed with this work for additional information
# regarding copyright ownership.  The ASF licenses this file
# to you under the Apache License, Version 2.0 (the
# "License"); you may not use this file except in compliance
# with the License.  You may obtain a copy of the License at
#
#   http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing,
# software distributed under the License is distributed on an
# "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
# KIND, either express or implied.  See the License for the
# specific language governing permissions and limitations
# under the License.
import hashlib
import math
from unittest.mock import MagicMock, patch

import pytest

from superset.utils.hashing import (
    _HASH_FUNCTIONS,
    get_hash_algorithm,
    hash_from_dict,
    hash_from_str,
)


def test_hash_from_str_sha256():
    """Test SHA-256 hashing produces expected output."""
    result = hash_from_str("test", algorithm="sha256")
    expected = "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"
    assert result == expected


def test_hash_from_str_md5():
    """Test MD5 hashing produces expected output."""
    result = hash_from_str("test", algorithm="md5")
    expected = "098f6bcd4621d373cade4e832627b4f6"
    assert result == expected


def test_hash_from_str_uses_configured_algorithm():
    """Test hash_from_str falls back to the configured algorithm."""
    with patch("superset.utils.hashing.get_hash_algorithm", return_value="sha256"):
        result = hash_from_str("test")
        expected = "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"
        assert result == expected

    with patch("superset.utils.hashing.get_hash_algorithm", return_value="md5"):
        result = hash_from_str("test")
        expected = "098f6bcd4621d373cade4e832627b4f6"
        assert result == expected


def test_hash_from_str_explicit_algorithm_skips_config():
    """Test that passing an explicit algorithm does not call get_hash_algorithm."""
    with patch("superset.utils.hashing.get_hash_algorithm") as mock_get_algo:
        hash_from_str("test", algorithm="md5")
        mock_get_algo.assert_not_called()


def test_hash_from_dict_deterministic():
    """Test dictionary hashing is deterministic."""
    obj = {"key": "value", "number": 42}
    hash1 = hash_from_dict(obj, algorithm="sha256")
    hash2 = hash_from_dict(obj, algorithm="sha256")
    assert hash1 == hash2


def test_hash_from_dict_key_order_invariant():
    """Test dictionary hashing is invariant to key order."""
    obj1 = {"a": 1, "b": 2, "c": 3}
    obj2 = {"c": 3, "a": 1, "b": 2}
    assert hash_from_dict(obj1, algorithm="sha256") == hash_from_dict(
        obj2, algorithm="sha256"
    )


def test_hash_from_dict_explicit_algorithm():
    """Test hash_from_dict with explicit algorithm override."""
    obj = {"key": "value"}
    md5_result = hash_from_dict(obj, algorithm="md5")
    sha256_result = hash_from_dict(obj, algorithm="sha256")
    assert len(md5_result) == 32
    assert len(sha256_result) == 64
    assert md5_result != sha256_result


def test_hash_from_dict_with_default_callable():
    """Test hash_from_dict with a custom default serializer."""

    class Custom:
        def __init__(self, val: int) -> None:
            self.val = val

    obj = {"item": Custom(99)}

    with patch("superset.utils.hashing.get_hash_algorithm", return_value="sha256"):
        result = hash_from_dict(obj, default=lambda o: o.val)
        assert isinstance(result, str)
        assert len(result) == 64

        # Same object should produce same hash
        result2 = hash_from_dict(obj, default=lambda o: o.val)
        assert result == result2


def test_hash_from_dict_ignore_nan_false():
    """Test hash_from_dict with ignore_nan=False produces a hash."""
    obj = {"value": math.nan, "normal": 42}
    result = hash_from_dict(obj, ignore_nan=False, algorithm="sha256")
    assert isinstance(result, str)
    assert len(result) == 64


def test_hash_from_dict_ignore_nan_true():
    """Test hash_from_dict with ignore_nan=True produces a valid hash."""
    obj = {"value": math.nan, "normal": 42}
    result = hash_from_dict(obj, ignore_nan=True, algorithm="sha256")
    assert isinstance(result, str)
    assert len(result) == 64


def test_hash_from_dict_nan_flag_changes_output():
    """Test that ignore_nan flag affects the hash output."""
    obj = {"value": math.nan, "normal": 42}
    hash_with_nan = hash_from_dict(obj, ignore_nan=False, algorithm="sha256")
    hash_ignore_nan = hash_from_dict(obj, ignore_nan=True, algorithm="sha256")
    assert hash_with_nan != hash_ignore_nan


def test_hash_algorithm_override():
    """Test explicit algorithm override bypasses config."""
    with patch("superset.utils.hashing.get_hash_algorithm", return_value="sha256"):
        result = hash_from_str("test", algorithm="md5")
        expected_md5 = "098f6bcd4621d373cade4e832627b4f6"
        assert result == expected_md5


def test_invalid_algorithm_raises():
    """Test invalid algorithm raises ValueError."""
    with pytest.raises(ValueError, match="Unsupported hash algorithm"):
        hash_from_str("test", algorithm="sha1")


def test_empty_string():
    """Test hashing empty string."""
    result = hash_from_str("", algorithm="sha256")
    expected = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    assert result == expected


def test_empty_string_md5():
    """Test hashing empty string with MD5."""
    result = hash_from_str("", algorithm="md5")
    expected = "d41d8cd98f00b204e9800998ecf8427e"
    assert result == expected


def test_empty_dict():
    """Test hashing empty dictionary."""
    result = hash_from_dict({}, algorithm="sha256")
    expected = hash_from_str("{}", algorithm="sha256")
    assert result == expected


def test_unicode_string():
    """Test hashing Unicode strings."""
    result = hash_from_str("Hello 世界 🌍", algorithm="sha256")
    expected = hashlib.sha256("Hello 世界 🌍".encode("utf-8")).hexdigest()
    assert result == expected


def test_nested_dict():
    """Test hashing nested dictionaries."""
    obj = {"outer": {"inner": {"deep": "value"}}, "list": [1, 2, 3]}
    result = hash_from_dict(obj, algorithm="sha256")
    assert isinstance(result, str)
    assert len(result) == 64


def test_different_dicts_produce_different_hashes():
    """Test that different dictionaries produce different hashes."""
    obj1 = {"key": "value1"}
    obj2 = {"key": "value2"}
    assert hash_from_dict(obj1, algorithm="sha256") != hash_from_dict(
        obj2, algorithm="sha256"
    )


def test_hash_consistency_across_runs():
    """Test that hashing is consistent across multiple invocations."""
    results = [hash_from_str("consistency_test", algorithm="sha256") for _ in range(10)]
    assert len(set(results)) == 1


def test_md5_vs_sha256_different_outputs():
    """Test that MD5 and SHA-256 produce different hashes for same input."""
    md5_result = hash_from_str("compare", algorithm="md5")
    sha256_result = hash_from_str("compare", algorithm="sha256")
    assert md5_result != sha256_result
    assert len(md5_result) == 32
    assert len(sha256_result) == 64


def test_get_hash_algorithm_reads_config():
    """Test get_hash_algorithm reads from Flask app config."""
    mock_app = MagicMock()
    mock_app.config = {"HASH_ALGORITHM": "sha256"}
    with patch("superset.utils.hashing.current_app", mock_app):
        assert get_hash_algorithm() == "sha256"

    mock_app.config = {"HASH_ALGORITHM": "md5"}
    with patch("superset.utils.hashing.current_app", mock_app):
        assert get_hash_algorithm() == "md5"


def test_hash_functions_lookup_table():
    """Test _HASH_FUNCTIONS contains expected algorithms."""
    assert "md5" in _HASH_FUNCTIONS
    assert "sha256" in _HASH_FUNCTIONS
    assert len(_HASH_FUNCTIONS) == 2


def test_hash_functions_produce_correct_digests():
    """Test _HASH_FUNCTIONS entries produce correct hex digests."""
    data = b"hello"
    assert _HASH_FUNCTIONS["md5"](data) == hashlib.md5(data).hexdigest()  # noqa: S324
    assert _HASH_FUNCTIONS["sha256"](data) == hashlib.sha256(data).hexdigest()


def test_hash_from_str_long_input():
    """Test hashing a long string."""
    long_str = "a" * 100_000
    result = hash_from_str(long_str, algorithm="sha256")
    expected = hashlib.sha256(long_str.encode("utf-8")).hexdigest()
    assert result == expected


def test_hash_from_str_special_characters():
    """Test hashing strings with special characters."""
    special = "line1\nline2\ttab\\backslash\x00null"
    result = hash_from_str(special, algorithm="sha256")
    expected = hashlib.sha256(special.encode("utf-8")).hexdigest()
    assert result == expected


def test_hash_from_dict_with_list_values():
    """Test hashing a dict containing list values."""
    obj = {"items": [1, "two", 3.0, None, True]}
    result = hash_from_dict(obj, algorithm="sha256")
    assert isinstance(result, str)
    assert len(result) == 64


def test_hash_from_dict_with_none_values():
    """Test hashing a dict containing None values."""
    obj = {"key": None}
    result = hash_from_dict(obj, algorithm="sha256")
    assert isinstance(result, str)
    assert len(result) == 64
