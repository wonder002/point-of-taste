package com.pointoftaste.core.auth.security;

import java.util.List;

public interface EndpointAccessPolicy {

  List<EndpointRule> rules();
}
