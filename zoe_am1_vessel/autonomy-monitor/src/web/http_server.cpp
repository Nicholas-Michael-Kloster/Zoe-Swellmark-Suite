#include "web/http_server.h"

#include <arpa/inet.h>
#include <netinet/in.h>
#include <poll.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <unistd.h>

#include <algorithm>
#include <cctype>
#include <cerrno>
#include <cstring>
#include <sstream>
#include <stdexcept>
#include <string>
#include <utility>

namespace zoe::am1 {

namespace {

constexpr size_t kMaxHeaderBytes = 16384;
constexpr size_t kMaxBodyBytes = 1048576;

const char* kCspHeaderValue =
    "default-src 'self'; script-src 'self'; style-src 'self'; "
    "img-src 'self' data:; connect-src 'self'; object-src 'none'; "
    "base-uri 'self'; frame-ancestors 'none'";

std::string to_lower_copy(const std::string& s) {
    std::string out;
    out.reserve(s.size());
    for (unsigned char ch : s) {
        out.push_back(static_cast<char>(std::tolower(ch)));
    }
    return out;
}

std::string trim_copy(const std::string& s) {
    size_t start = 0;
    while (start < s.size() && std::isspace(static_cast<unsigned char>(s[start]))) {
        ++start;
    }
    size_t end = s.size();
    while (end > start && std::isspace(static_cast<unsigned char>(s[end - 1]))) {
        --end;
    }
    return s.substr(start, end - start);
}

bool send_all(int fd, const std::string& data) {
    size_t sent_total = 0;
    while (sent_total < data.size()) {
        const ssize_t n = ::send(
            fd,
            data.data() + sent_total,
            data.size() - sent_total,
            MSG_NOSIGNAL);
        if (n < 0) {
            if (errno == EINTR) {
                continue;
            }
            return false;
        }
        if (n == 0) {
            return false;
        }
        sent_total += static_cast<size_t>(n);
    }
    return true;
}

std::string serialize_http_response(const HttpResponse& resp) {
    std::ostringstream oss;
    oss << "HTTP/1.1 " << resp.status_code << " " << resp.status_text << "\r\n";
    oss << "Content-Type: " << resp.content_type << "\r\n";
    oss << "Content-Length: " << resp.body.size() << "\r\n";
    oss << "Content-Security-Policy: " << kCspHeaderValue << "\r\n";
    oss << "X-Content-Type-Options: nosniff\r\n";
    oss << "X-Frame-Options: DENY\r\n";
    oss << "Referrer-Policy: no-referrer\r\n";
    oss << "Cache-Control: no-store\r\n";
    oss << "Connection: close\r\n\r\n";
    oss << resp.body;
    return oss.str();
}

}  // namespace

HttpServer::HttpServer(HttpServerConfig config, HandlerFn handler)
    : config_(std::move(config)), handler_(std::move(handler)) {}

HttpServer::~HttpServer() {
    stop();
}

bool HttpServer::is_loopback_ipv4(const std::string& ip) {
    struct in_addr addr{};
    if (::inet_pton(AF_INET, ip.c_str(), &addr) != 1) {
        return false;
    }
    const uint32_t host_ip = ntohl(addr.s_addr);
    return ((host_ip >> 24U) & 0xFFU) == 127U;
}

bool HttpServer::has_path_traversal(const std::string& raw_target) {
    if (raw_target.empty() || raw_target[0] != '/') {
        return true;
    }
    if (raw_target.find('\0') != std::string::npos ||
        raw_target.find('\\') != std::string::npos ||
        raw_target.find("..") != std::string::npos) {
        return true;
    }
    const std::string lower = to_lower_copy(raw_target);
    if (lower.find("%2e") != std::string::npos ||
        lower.find("%2f") != std::string::npos ||
        lower.find("%5c") != std::string::npos ||
        lower.find("%00") != std::string::npos) {
        return true;
    }
    return false;
}

void HttpServer::start() {
    if (running_.load()) {
        return;
    }

    struct in_addr addr{};
    if (::inet_pton(AF_INET, config_.bind_ip.c_str(), &addr) != 1) {
        throw std::invalid_argument("Invalid IPv4 bind address: " + config_.bind_ip);
    }
    if (!config_.allow_non_loopback && !is_loopback_ipv4(config_.bind_ip)) {
        throw std::invalid_argument(
            "Refusing non-loopback bind IP without --allow-non-loopback: " +
            config_.bind_ip);
    }

    if (::pipe(wakeup_pipe_) != 0) {
        throw std::runtime_error("Failed creating server wakeup pipe");
    }

    listen_fd_ = ::socket(AF_INET, SOCK_STREAM, 0);
    if (listen_fd_ < 0) {
        ::close(wakeup_pipe_[0]);
        ::close(wakeup_pipe_[1]);
        wakeup_pipe_[0] = wakeup_pipe_[1] = -1;
        throw std::runtime_error("Failed creating TCP socket");
    }

    int opt = 1;
    ::setsockopt(listen_fd_, SOL_SOCKET, SO_REUSEADDR, &opt, sizeof(opt));

    struct sockaddr_in sa{};
    sa.sin_family = AF_INET;
    sa.sin_addr = addr;
    sa.sin_port = htons(config_.port);

    if (::bind(listen_fd_, reinterpret_cast<struct sockaddr*>(&sa), sizeof(sa)) < 0) {
        const int err = errno;
        ::close(listen_fd_);
        ::close(wakeup_pipe_[0]);
        ::close(wakeup_pipe_[1]);
        listen_fd_ = -1;
        wakeup_pipe_[0] = wakeup_pipe_[1] = -1;
        throw std::runtime_error(
            "Failed binding HTTP server to " + config_.bind_ip + ":" +
            std::to_string(config_.port) + " (" + std::strerror(err) + ")");
    }

    if (::listen(listen_fd_, config_.backlog) < 0) {
        ::close(listen_fd_);
        ::close(wakeup_pipe_[0]);
        ::close(wakeup_pipe_[1]);
        listen_fd_ = -1;
        wakeup_pipe_[0] = wakeup_pipe_[1] = -1;
        throw std::runtime_error("Failed listening on HTTP socket");
    }

    struct sockaddr_in bound_sa{};
    socklen_t len = sizeof(bound_sa);
    if (::getsockname(listen_fd_, reinterpret_cast<struct sockaddr*>(&bound_sa), &len) == 0) {
        bound_port_.store(ntohs(bound_sa.sin_port));
    } else {
        bound_port_.store(config_.port);
    }

    running_.store(true);
    accept_thread_ = std::thread(&HttpServer::serve_loop, this);
}

void HttpServer::stop() {
    const bool was_running = running_.exchange(false);
    if (wakeup_pipe_[1] >= 0) {
        const char byte = 1;
        const ssize_t ignored = ::write(wakeup_pipe_[1], &byte, 1);
        (void)ignored;
    }
    if (accept_thread_.joinable()) {
        accept_thread_.join();
    }
    if (listen_fd_ >= 0) {
        ::close(listen_fd_);
        listen_fd_ = -1;
    }
    if (wakeup_pipe_[0] >= 0) {
        ::close(wakeup_pipe_[0]);
        wakeup_pipe_[0] = -1;
    }
    if (wakeup_pipe_[1] >= 0) {
        ::close(wakeup_pipe_[1]);
        wakeup_pipe_[1] = -1;
    }
    if (was_running) {
        bound_port_.store(0);
    }
}

void HttpServer::wait() {
    if (accept_thread_.joinable()) {
        accept_thread_.join();
    }
}

void HttpServer::serve_loop() {
    while (running_.load()) {
        struct pollfd pfds[2]{};
        pfds[0].fd = listen_fd_;
        pfds[0].events = POLLIN;
        pfds[1].fd = wakeup_pipe_[0];
        pfds[1].events = POLLIN;

        const int rc = ::poll(pfds, 2, -1);
        if (rc < 0) {
            if (errno == EINTR) {
                continue;
            }
            break;
        }
        if ((pfds[1].revents & POLLIN) != 0 || !running_.load()) {
            break;
        }
        if ((pfds[0].revents & POLLIN) != 0) {
            struct sockaddr_in peer{};
            socklen_t peer_len = sizeof(peer);
            const int client_fd =
                ::accept(listen_fd_, reinterpret_cast<struct sockaddr*>(&peer), &peer_len);
            if (client_fd < 0) {
                if (errno == EINTR || errno == EAGAIN || errno == EWOULDBLOCK) {
                    continue;
                }
                break;
            }
            handle_client(client_fd);
            ::close(client_fd);
        }
    }
}

void HttpServer::handle_client(int client_fd) {
    struct timeval tv{};
    tv.tv_sec = 5;
    tv.tv_usec = 0;
    ::setsockopt(client_fd, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof(tv));
    ::setsockopt(client_fd, SOL_SOCKET, SO_SNDTIMEO, &tv, sizeof(tv));

    std::string raw;
    raw.reserve(2048);
    char buf[2048];
    size_t header_end = std::string::npos;

    while (raw.size() < kMaxHeaderBytes) {
        const ssize_t n = ::recv(client_fd, buf, sizeof(buf), 0);
        if (n <= 0) {
            break;
        }
        raw.append(buf, static_cast<size_t>(n));
        header_end = raw.find("\r\n\r\n");
        if (header_end != std::string::npos) {
            break;
        }
    }

    if (header_end == std::string::npos) {
        const HttpResponse err{
            400, "Bad Request", "application/json; charset=utf-8",
            "{\"error\":\"Malformed or oversized HTTP request\",\"advisory_only\":true}\n"};
        send_all(client_fd, serialize_http_response(err));
        return;
    }

    const std::string header_block = raw.substr(0, header_end);
    std::string body_already = raw.substr(header_end + 4);

    std::istringstream hss(header_block);
    std::string request_line;
    if (!std::getline(hss, request_line)) {
        const HttpResponse err{
            400, "Bad Request", "application/json; charset=utf-8",
            "{\"error\":\"Empty request line\",\"advisory_only\":true}\n"};
        send_all(client_fd, serialize_http_response(err));
        return;
    }
    if (!request_line.empty() && request_line.back() == '\r') {
        request_line.pop_back();
    }

    std::istringstream rlss(request_line);
    std::string method;
    std::string raw_target;
    std::string version;
    rlss >> method >> raw_target >> version;
    if (method.empty() || raw_target.empty() || version.empty()) {
        const HttpResponse err{
            400, "Bad Request", "application/json; charset=utf-8",
            "{\"error\":\"Invalid HTTP request line\",\"advisory_only\":true}\n"};
        send_all(client_fd, serialize_http_response(err));
        return;
    }

    size_t content_length = 0;
    std::string hline;
    while (std::getline(hss, hline)) {
        if (!hline.empty() && hline.back() == '\r') {
            hline.pop_back();
        }
        const size_t colon = hline.find(':');
        if (colon == std::string::npos) {
            continue;
        }
        const std::string key = to_lower_copy(trim_copy(hline.substr(0, colon)));
        const std::string val = trim_copy(hline.substr(colon + 1));
        if (key == "content-length") {
            try {
                const long long cl = std::stoll(val);
                if (cl < 0 || static_cast<size_t>(cl) > kMaxBodyBytes) {
                    const HttpResponse err{
                        413, "Payload Too Large", "application/json; charset=utf-8",
                        "{\"error\":\"Request body exceeds limit\",\"advisory_only\":true}\n"};
                    send_all(client_fd, serialize_http_response(err));
                    return;
                }
                content_length = static_cast<size_t>(cl);
            } catch (...) {
                const HttpResponse err{
                    400, "Bad Request", "application/json; charset=utf-8",
                    "{\"error\":\"Invalid Content-Length\",\"advisory_only\":true}\n"};
                send_all(client_fd, serialize_http_response(err));
                return;
            }
        }
    }

    while (body_already.size() < content_length) {
        const size_t remaining = content_length - body_already.size();
        const size_t to_read = std::min(sizeof(buf), remaining);
        const ssize_t n = ::recv(client_fd, buf, to_read, 0);
        if (n <= 0) {
            break;
        }
        body_already.append(buf, static_cast<size_t>(n));
    }
    if (body_already.size() > content_length) {
        body_already.resize(content_length);
    }

    if (has_path_traversal(raw_target)) {
        const HttpResponse err{
            403, "Forbidden", "application/json; charset=utf-8",
            "{\"error\":\"Rejected path traversal or invalid target\",\"advisory_only\":true}\n"};
        send_all(client_fd, serialize_http_response(err));
        return;
    }

    HttpRequest req;
    req.method = method;
    const size_t qpos = raw_target.find('?');
    if (qpos == std::string::npos) {
        req.path = raw_target;
    } else {
        req.path = raw_target.substr(0, qpos);
        req.query = raw_target.substr(qpos + 1);
    }
    req.body = std::move(body_already);

    HttpResponse resp;
    if (handler_) {
        resp = handler_(req);
    } else {
        resp = HttpResponse{
            500, "Internal Server Error", "application/json; charset=utf-8",
            "{\"error\":\"No handler registered\",\"advisory_only\":true}\n"};
    }
    send_all(client_fd, serialize_http_response(resp));
}

}  // namespace zoe::am1
