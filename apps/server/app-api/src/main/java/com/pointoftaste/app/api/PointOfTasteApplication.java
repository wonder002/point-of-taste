package com.pointoftaste.app.api;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication(scanBasePackages = "com.pointoftaste")
public class PointOfTasteApplication {
  public static void main(String[] args) {
    SpringApplication.run(PointOfTasteApplication.class, args);
  }
}
