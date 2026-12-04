#ifndef ZOE_AM1_WEB_API_HANDLERS_H
#define ZOE_AM1_WEB_API_HANDLERS_H

#include <functional>
#include <mutex>
#include <string>

namespace zoe::am1 {

struct HttpRequest {
    std::string method;
    std::string path;
    std::string query;
    std::string body;
};

struct HttpResponse {
    int status_code{200};
    std::string status_text{"OK"};
    std::string content_type{"application/json; charset=utf-8"};
    std::string body;
};

using DemoRunnerFn =
    std::function<std::string(const std::string& subject, const std::string& session)>;

class ApiHandlers {
public:
    ApiHandlers(std::string output_dir,
                std::string static_dir,
                DemoRunnerFn demo_runner = nullptr);

    HttpResponse handle(const HttpRequest& req);

    static bool is_valid_identifier(const std::string& id);
    static std::string json_escape(const std::string& s);
    static std::string constitutional_invariants_json();

private:
    HttpResponse handle_get_patients();
    HttpResponse handle_get_patient_sessions(const std::string& subject);
    HttpResponse handle_get_session_summary(const std::string& subject,
                                            const std::string& session);
    HttpResponse handle_get_autonomy_trend(const std::string& subject);
    HttpResponse handle_get_blackbox(const std::string& subject,
                                     const std::string& session);
    HttpResponse handle_post_demo_run(const HttpRequest& req);
    HttpResponse handle_static_file(const std::string& url_path);

    std::string output_dir_;
    std::string static_dir_;
    DemoRunnerFn demo_runner_;
    std::mutex io_mutex_;
};

}  // namespace zoe::am1

#endif  // ZOE_AM1_WEB_API_HANDLERS_H
