package com.pointoftaste.app.api.member;

import com.pointoftaste.core.auth.domain.MemberActor;
import com.pointoftaste.core.auth.security.CurrentActor;
import com.pointoftaste.core.member.domain.Member;
import com.pointoftaste.core.member.service.MemberService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import java.time.Instant;
import java.util.UUID;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

@RestController
public class MemberController {
  private final MemberService memberService;

  public MemberController(MemberService memberService) {
    this.memberService = memberService;
  }

  @PostMapping(MemberApiPaths.MEMBERS)
  public ResponseEntity<MemberResponse> register(
      @CurrentActor MemberActor actor, @Valid @RequestBody RegisterMemberRequest request) {
    Member saved = memberService.register(request.displayName());
    return ResponseEntity.status(HttpStatus.CREATED)
        .body(new MemberResponse(saved.publicId(), saved.displayName(), saved.createdAt()));
  }

  @GetMapping(MemberApiPaths.MEMBER_BY_ID)
  public MemberResponse getByPublicId(@PathVariable UUID publicId) {
    Member found =
        memberService
            .findByPublicId(publicId)
            .orElseThrow(
                () -> new ResponseStatusException(HttpStatus.NOT_FOUND, "Member not found"));
    return new MemberResponse(found.publicId(), found.displayName(), found.createdAt());
  }

  public record RegisterMemberRequest(@NotBlank @Size(max = 80) String displayName) {}

  public record MemberResponse(UUID publicId, String displayName, Instant createdAt) {}
}
