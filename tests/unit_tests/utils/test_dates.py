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
from datetime import datetime, timezone
from unittest.mock import patch

import pytz

from superset.utils.dates import datetime_to_epoch, now_as_float


def test_datetime_to_epoch_naive() -> None:
    dttm = datetime(2021, 1, 1, 0, 0, 0)
    assert datetime_to_epoch(dttm) == 1609459200000.0


def test_datetime_to_epoch_aware() -> None:
    dttm = datetime(2021, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
    assert datetime_to_epoch(dttm) == 1609459200000.0


def test_datetime_to_epoch_aware_pytz() -> None:
    dttm = pytz.utc.localize(datetime(2021, 1, 1, 0, 0, 0))
    assert datetime_to_epoch(dttm) == 1609459200000.0


def test_now_as_float_returns_positive_epoch_ms() -> None:
    result = now_as_float()
    assert result > 0
    assert isinstance(result, float)


def test_now_as_float_uses_utc() -> None:
    fixed_utc = datetime(2021, 6, 15, 12, 0, 0, tzinfo=timezone.utc)
    with patch("superset.utils.dates.datetime") as mock_dt:
        mock_dt.now.return_value = fixed_utc
        mock_dt.side_effect = lambda *args, **kw: datetime(*args, **kw)
        result = now_as_float()
    expected = datetime_to_epoch(fixed_utc)
    assert result == expected
