#ifndef ZOE_AM1_WEB_HTTP_SERVER_H
#define ZOE_AM1_WEB_HTTP_SERVER_H

#include <atomic>
#include <cstdint>
#include <functional>
#include <string>
#include <thread>

#include "web/api_handlers.h"

namespace zoe::am1 {

struct HttpServerConfig {
    std::string bind_ip{"127.0.0.1"};
    uint16_t port{8080};
    bool allow_non_loopback{false};
    int backlog{32};
};

class HttpServer {
public:
    using HandlerFn = std::function<HttpResponse(const HttpRequest&)>;

    HttpServer(HttpServerConfig config, HandlerFn handler);
    ~HttpServer();

    HttpServer(const HttpServer&) = delete;
    HttpServer& operator=(const HttpServer&) = delete;

    static bool is_loopback_ipv4(const std::string& ip);
    static bool has_path_traversal(const std::string& raw_target);

    void start();
    void stop();
    void wait();

    bool is_running() const { return running_.load(); }
    uint16_t bound_port() const { return bound_port_.load(); }
    const std::string& bind_ip() const { return config_.bind_ip; }

private:
    void serve_loop();
    void handle_client(int client_fd);

    HttpServerConfig config_;
    HandlerFn handler_;
    int listen_fd_{-1};
    int wakeup_pipe_[2]{-1, -1};
    std::atomic<bool> running_{false};
    std::atomic<uint16_t> bound_port_{0};
    std::thread accept_thread_;
};

}  // namespace zoe::am1

#endif  // ZOE_AM1_WEB_HTTP_SERVER_H
