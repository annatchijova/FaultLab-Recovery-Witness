#ifdef __QNX__
// Must precede every other include: QNX's <unistd.h> hides fork(), which its
// own <sys/process.h> calls from vfork(), under strict ISO C++
// (-std=c++17 without GNU extensions). <filesystem> below already drags in
// <unistd.h> transitively, so this feature-test macro only works defined
// ahead of it. Restores POSIX visibility without relaxing -std=c++17 to
// -std=gnu++17.
#define _QNX_SOURCE
#endif

#include <filesystem>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
#include <cctype>
#ifndef _WIN32
#include <cerrno>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
#endif

namespace {

struct Event {
    int sequence;
    const char* event_type;
};

struct Scenario {
    std::string fault;
    std::string outcome;
    std::vector<Event> events;
};

void print_usage() {
    std::cout << "Usage: ecu_bench --fault <power_drop|message_loss|recovery_incomplete|nominal_exchange|partial_capture|divergent_trace> "
                 "--case-id <id> --run-id <id> --oracle-file <path> [--interactive]\n";
}

void validate_identifier(const std::string& value, const char* name) {
    if (value.empty() || value.size() > 128) {
        throw std::invalid_argument(std::string(name) + " must contain 1..128 characters");
    }
    for (unsigned char character : value) {
        if (!std::isalnum(character) && character != '-' && character != '_' &&
            character != '.') {
            throw std::invalid_argument(
                std::string(name) + " contains an unsupported character");
        }
    }
}

Scenario scenario_for(const std::string& fault) {
    if (fault == "power_drop") {
        return {fault, "module_restarted", {
            {1, "diagnostic_request"},
            {2, "response_timeout"},
            {3, "module_restart"},
            {4, "module_initialized"},
        }};
    }
    if (fault == "message_loss") {
        return {fault, "transport_timeout_without_restart", {
            {1, "diagnostic_request"},
            {2, "response_timeout"},
            {3, "transport_recovered"},
        }};
    }
    if (fault == "recovery_incomplete") {
        return {fault, "module_not_ready_after_recovery", {
            {1, "diagnostic_request"},
            {2, "persistence_interrupted"},
            {3, "recovery_started"},
            {4, "module_not_ready"},
        }};
    }
    if (fault == "nominal_exchange") {
        return {fault, "diagnostic_exchange_completed", {
            {1, "diagnostic_request"},
            {2, "diagnostic_response"},
            {3, "module_ready"},
        }};
    }
    if (fault == "partial_capture") {
        return {fault, "capture_ended_before_recovery", {
            {1, "diagnostic_request"},
            {2, "response_timeout"},
        }};
    }
    if (fault == "divergent_trace") {
        return {fault, "visible_sequence_outside_catalogue", {
            {1, "diagnostic_request"},
            {2, "response_timeout"},
            {3, "module_ready"},
        }};
    }
    throw std::invalid_argument("unknown fault scenario: " + fault);
}

void write_oracle(const std::filesystem::path& path, const Scenario& scenario) {
#ifdef _WIN32
    std::ofstream output(path);
    if (!output) {
        throw std::runtime_error("cannot open oracle file: " + path.string());
    }
    output << "{\"schema_version\":\"oracle.v1\",\"fault\":\""
           << scenario.fault << "\",\"outcome\":\"" << scenario.outcome
           << "\"}\n";
    output.close();
    if (!output) {
        throw std::runtime_error("cannot persist oracle file: " + path.string());
    }
#else
    int descriptor = ::open(path.c_str(), O_WRONLY | O_CREAT | O_EXCL,
                            S_IRUSR | S_IWUSR);
    if (descriptor < 0) {
        throw std::runtime_error("cannot create oracle file: " + path.string());
    }
    if (::fchmod(descriptor, S_IRUSR | S_IWUSR) != 0) {
        ::close(descriptor);
        ::unlink(path.c_str());
        throw std::runtime_error("cannot restrict oracle file permissions: " + path.string());
    }
    const std::string contents = "{\"schema_version\":\"oracle.v1\",\"fault\":\"" +
        scenario.fault + "\",\"outcome\":\"" + scenario.outcome + "\"}\n";
    std::size_t written = 0;
    try {
        while (written < contents.size()) {
            const ssize_t count = ::write(descriptor, contents.data() + written,
                                          contents.size() - written);
            if (count < 0 && errno == EINTR) continue;
            if (count <= 0) {
                throw std::runtime_error("cannot persist oracle file: " + path.string());
            }
            written += static_cast<std::size_t>(count);
        }
        const int close_status = ::close(descriptor);
        descriptor = -1;
        if (close_status != 0) {
            throw std::runtime_error("cannot close oracle file: " + path.string());
        }
    } catch (...) {
        if (descriptor >= 0) ::close(descriptor);
        ::unlink(path.c_str());
        throw;
    }
#endif
}

void await_request(const Event* pending = nullptr) {
    std::string command;
    while (std::getline(std::cin, command)) {
        if (command == "NEXT") return;
        if (pending == nullptr || (command != "CHECK_RESTART" && command != "CHECK_RECOVERY")) {
            throw std::runtime_error("unknown or unavailable observation request");
        }
        const std::string expected = command == "CHECK_RESTART" ? "module_restart" : "recovery_started";
        std::cout << (expected == pending->event_type ? "YES" : "NO") << std::endl;
    }
    throw std::runtime_error("incomplete observation request");
}

void write_public_events(
    const Scenario& scenario,
    const std::string& case_id,
    const std::string& run_id, bool interactive) {
    for (const Event& event : scenario.events) {
        if (interactive) await_request(&event);
        std::cout << "{\"schema_version\":\"event.v1\","
                     "\"case_id\":\"" << case_id << "\","
                     "\"run_id\":\"" << run_id << "\","
                     "\"sequence\":" << event.sequence << ","
                     "\"source\":\"bench\","
                     "\"clock_domain\":\"simulated\","
                     "\"event_type\":\"" << event.event_type << "\","
                     "\"observed\":true}\n";
        if (interactive) std::cout.flush();
    }
    if (interactive) {
        await_request();
        std::cout << "END" << std::endl;
    }
}

}  // namespace

int main(int argc, char** argv) {
    try {
        if (argc == 2 && std::string(argv[1]) == "--help") {
            print_usage();
            return 0;
        }
        const bool interactive = argc == 10 && std::string(argv[9]) == "--interactive";
        if ((argc != 9 && !interactive) || std::string(argv[1]) != "--fault" ||
            std::string(argv[3]) != "--case-id" ||
            std::string(argv[5]) != "--run-id" ||
            std::string(argv[7]) != "--oracle-file") {
            print_usage();
            return 2;
        }

        const Scenario scenario = scenario_for(argv[2]);
        validate_identifier(argv[4], "case-id");
        validate_identifier(argv[6], "run-id");
        write_public_events(scenario, argv[4], argv[6], interactive);
        std::cout.flush();
        if (!std::cout) throw std::runtime_error("cannot write public events");
        write_oracle(argv[8], scenario);
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "ecu_bench: " << error.what() << '\n';
        return 1;
    }
}
