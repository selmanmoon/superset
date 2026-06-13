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

import socket
import subprocess
from unittest.mock import MagicMock, patch

from superset.utils.network import is_host_up, is_hostname_valid, is_port_open


def test_is_port_open_success() -> None:
    """Port is reachable on the first address returned by getaddrinfo."""
    fake_addr = (socket.AF_INET, socket.SOCK_STREAM, 0, "", ("127.0.0.1", 8088))
    mock_socket = MagicMock()

    with (
        patch("superset.utils.network.socket.getaddrinfo", return_value=[fake_addr]),
        patch("superset.utils.network.socket.socket", return_value=mock_socket),
    ):
        assert is_port_open("localhost", 8088) is True

    mock_socket.settimeout.assert_called_once_with(5)
    mock_socket.connect.assert_called_once_with(("127.0.0.1", 8088))
    mock_socket.shutdown.assert_called_once_with(socket.SHUT_RDWR)
    mock_socket.close.assert_called_once()


def test_is_port_open_failure_all_addresses() -> None:
    """All addresses raise OSError — port is not open."""
    fake_addr = (socket.AF_INET, socket.SOCK_STREAM, 0, "", ("127.0.0.1", 8088))
    mock_socket = MagicMock()
    mock_socket.connect.side_effect = OSError("Connection refused")

    with (
        patch("superset.utils.network.socket.getaddrinfo", return_value=[fake_addr]),
        patch("superset.utils.network.socket.socket", return_value=mock_socket),
    ):
        assert is_port_open("localhost", 8088) is False

    mock_socket.close.assert_called_once()


def test_is_port_open_multiple_addresses_second_succeeds() -> None:
    """First address fails, second succeeds."""
    fake_addr1 = (socket.AF_INET6, socket.SOCK_STREAM, 0, "", ("::1", 8088, 0, 0))
    fake_addr2 = (socket.AF_INET, socket.SOCK_STREAM, 0, "", ("127.0.0.1", 8088))

    mock_socket_fail = MagicMock()
    mock_socket_fail.connect.side_effect = OSError("Connection refused")

    mock_socket_ok = MagicMock()

    with (
        patch(
            "superset.utils.network.socket.getaddrinfo",
            return_value=[fake_addr1, fake_addr2],
        ),
        patch(
            "superset.utils.network.socket.socket",
            side_effect=[mock_socket_fail, mock_socket_ok],
        ),
    ):
        assert is_port_open("localhost", 8088) is True

    mock_socket_fail.close.assert_called_once()
    mock_socket_ok.close.assert_called_once()


def test_is_port_open_no_addresses() -> None:
    """getaddrinfo returns an empty list — port is not open."""
    with patch("superset.utils.network.socket.getaddrinfo", return_value=[]):
        assert is_port_open("localhost", 8088) is False


def test_is_hostname_valid_success() -> None:
    """Hostname resolves successfully."""
    with patch("superset.utils.network.socket.getaddrinfo", return_value=[("fake",)]):
        assert is_hostname_valid("example.com") is True


def test_is_hostname_valid_failure() -> None:
    """Hostname fails to resolve."""
    with patch(
        "superset.utils.network.socket.getaddrinfo",
        side_effect=socket.gaierror("Name or service not known"),
    ):
        assert is_hostname_valid("invalid.host.test") is False


@patch("superset.utils.network.platform.system", return_value="Linux")
@patch("superset.utils.network.subprocess.call", return_value=0)
def test_is_host_up_success_linux(mock_call: MagicMock, mock_system: MagicMock) -> None:
    """Ping succeeds on Linux (exit code 0)."""
    assert is_host_up("example.com") is True
    mock_call.assert_called_once_with(["ping", "-c", "1", "example.com"], timeout=5)


@patch("superset.utils.network.platform.system", return_value="Windows")
@patch("superset.utils.network.subprocess.call", return_value=0)
def test_is_host_up_success_windows(
    mock_call: MagicMock, mock_system: MagicMock
) -> None:
    """Ping succeeds on Windows (uses -n flag)."""
    assert is_host_up("example.com") is True
    mock_call.assert_called_once_with(["ping", "-n", "1", "example.com"], timeout=5)


@patch("superset.utils.network.platform.system", return_value="Linux")
@patch("superset.utils.network.subprocess.call", return_value=1)
def test_is_host_up_failure(mock_call: MagicMock, mock_system: MagicMock) -> None:
    """Ping fails (non-zero exit code)."""
    assert is_host_up("unreachable.host") is False


@patch("superset.utils.network.platform.system", return_value="Linux")
@patch(
    "superset.utils.network.subprocess.call",
    side_effect=subprocess.TimeoutExpired(cmd="ping", timeout=5),
)
def test_is_host_up_timeout(mock_call: MagicMock, mock_system: MagicMock) -> None:
    """Ping times out — host is considered down."""
    assert is_host_up("slow.host") is False
