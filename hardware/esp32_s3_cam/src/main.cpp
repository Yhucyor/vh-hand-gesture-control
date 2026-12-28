
#include <Arduino.h>
#include <WiFi.h>
#include "esp_camera.h"
#include "esp_http_server.h"

// ================================
// WIFI CONFIGURATION
// ================================
#if __has_include("wifi_config.h")
#include "wifi_config.h"
#else
#include "wifi_config.example.h"
#endif

// ================================
// ESP32-S3-NT1698 CAMERA PINOUT
// OV2640
// ================================
#define PWDN_GPIO_NUM     -1
#define RESET_GPIO_NUM    -1
#define XCLK_GPIO_NUM     15
#define SIOD_GPIO_NUM     4
#define SIOC_GPIO_NUM     5

#define Y9_GPIO_NUM       16
#define Y8_GPIO_NUM       17
#define Y7_GPIO_NUM       18
#define Y6_GPIO_NUM       12
#define Y5_GPIO_NUM       10
#define Y4_GPIO_NUM       8
#define Y3_GPIO_NUM       9
#define Y2_GPIO_NUM       11

#define VSYNC_GPIO_NUM    6
#define HREF_GPIO_NUM     7
#define PCLK_GPIO_NUM     13

httpd_handle_t camera_httpd = NULL;

// ================================
// WEB PAGE
// ================================
static const char INDEX_HTML[] PROGMEM = R"rawliteral(
<!DOCTYPE html>
<html>
<head>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>ESP32-S3 Camera</title>
    <style>
        body {
            font-family: Arial;
            text-align: center;
            background: #202124;
            color: white;
        }
        img {
            width: 90%;
            max-width: 800px;
            border: 2px solid white;
            border-radius: 10px;
        }
    </style>
</head>
<body>
    <h2>ESP32-S3 CAM - OV2640</h2>
    <p>Live Camera Stream</p>
    <img src="/stream">
</body>
</html>
)rawliteral";

// ================================
// ROOT PAGE HANDLER
// ================================
static esp_err_t index_handler(httpd_req_t *req) {
    httpd_resp_set_type(req, "text/html");
    return httpd_resp_send(
        req,
        INDEX_HTML,
        HTTPD_RESP_USE_STRLEN
    );
}

// ================================
// CAMERA STREAM HANDLER
// ================================
static esp_err_t stream_handler(httpd_req_t *req) {
    camera_fb_t *fb = NULL;
    esp_err_t res = ESP_OK;

    char part_buf[128];

    static const char* STREAM_CONTENT_TYPE =
        "multipart/x-mixed-replace;boundary=frame";

    static const char* STREAM_BOUNDARY =
        "\r\n--frame\r\n";

    static const char* STREAM_PART =
        "Content-Type: image/jpeg\r\n"
        "Content-Length: %u\r\n\r\n";

    res = httpd_resp_set_type(req, STREAM_CONTENT_TYPE);

    if (res != ESP_OK) {
        return res;
    }

    httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");

    while (true) {
        fb = esp_camera_fb_get();

        if (!fb) {
            Serial.println("Camera capture failed");
            res = ESP_FAIL;
        } else {
            res = httpd_resp_send_chunk(
                req,
                STREAM_BOUNDARY,
                strlen(STREAM_BOUNDARY)
            );

            if (res == ESP_OK) {
                size_t hlen = snprintf(
                    part_buf,
                    sizeof(part_buf),
                    STREAM_PART,
                    fb->len
                );

                res = httpd_resp_send_chunk(
                    req,
                    part_buf,
                    hlen
                );
            }

            if (res == ESP_OK) {
                res = httpd_resp_send_chunk(
                    req,
                    (const char*)fb->buf,
                    fb->len
                );
            }

            esp_camera_fb_return(fb);
            fb = NULL;
        }

        if (res != ESP_OK) {
            break;
        }
    }

    return res;
}

// ================================
// START WEB SERVER
// ================================
void startCameraServer() {
    httpd_config_t config = HTTPD_DEFAULT_CONFIG();

    config.server_port = 80;
    config.max_uri_handlers = 4;

    httpd_uri_t index_uri = {
        .uri = "/",
        .method = HTTP_GET,
        .handler = index_handler,
        .user_ctx = NULL
    };

    httpd_uri_t stream_uri = {
        .uri = "/stream",
        .method = HTTP_GET,
        .handler = stream_handler,
        .user_ctx = NULL
    };

    if (httpd_start(&camera_httpd, &config) == ESP_OK) {
        httpd_register_uri_handler(camera_httpd, &index_uri);
        httpd_register_uri_handler(camera_httpd, &stream_uri);

        Serial.println("Camera Web Server started!");
    } else {
        Serial.println("Failed to start Web Server!");
    }
}

// ================================
// SETUP
// ================================
void setup() {
    Serial.begin(115200);
    delay(1500);

    Serial.println();
    Serial.println("==============================");
    Serial.println("ESP32-S3 CAM WEB SERVER");
    Serial.println("==============================");

    // Camera configuration
    camera_config_t config;

    config.ledc_channel = LEDC_CHANNEL_0;
    config.ledc_timer = LEDC_TIMER_0;

    config.pin_d0 = Y2_GPIO_NUM;
    config.pin_d1 = Y3_GPIO_NUM;
    config.pin_d2 = Y4_GPIO_NUM;
    config.pin_d3 = Y5_GPIO_NUM;
    config.pin_d4 = Y6_GPIO_NUM;
    config.pin_d5 = Y7_GPIO_NUM;
    config.pin_d6 = Y8_GPIO_NUM;
    config.pin_d7 = Y9_GPIO_NUM;

    config.pin_xclk = XCLK_GPIO_NUM;
    config.pin_pclk = PCLK_GPIO_NUM;
    config.pin_vsync = VSYNC_GPIO_NUM;
    config.pin_href = HREF_GPIO_NUM;

    config.pin_sccb_sda = SIOD_GPIO_NUM;
    config.pin_sccb_scl = SIOC_GPIO_NUM;

    config.pin_pwdn = PWDN_GPIO_NUM;
    config.pin_reset = RESET_GPIO_NUM;

    config.xclk_freq_hz = 20000000;
    config.pixel_format = PIXFORMAT_JPEG;

    config.frame_size = FRAMESIZE_QVGA;
    config.jpeg_quality = 12;
    config.fb_count = 1;

    // Initialize camera
    Serial.println("Initializing camera...");

    esp_err_t err = esp_camera_init(&config);

    if (err != ESP_OK) {
        Serial.printf(
            "Camera initialization failed: 0x%x\n",
            err
        );
        return;
    }

    Serial.println("Camera initialized successfully!");

    // Connect Wi-Fi
    WiFi.mode(WIFI_STA);
    WiFi.begin(ssid, password);

    Serial.print("Connecting to Wi-Fi");

    int attempts = 0;

    while (WiFi.status() != WL_CONNECTED && attempts < 30) {
        delay(500);
        Serial.print(".");
        attempts++;
    }

    if (WiFi.status() != WL_CONNECTED) {
        Serial.println("\nWi-Fi connection failed!");
        return;
    }

    Serial.println("\nWi-Fi connected!");

    Serial.print("IP Address: ");
    Serial.println(WiFi.localIP());

    // Start camera server
    startCameraServer();

    Serial.println("==============================");
    Serial.println("READY TO STREAM!");
    Serial.println("==============================");
}

void loop() {
    delay(1000);
}
