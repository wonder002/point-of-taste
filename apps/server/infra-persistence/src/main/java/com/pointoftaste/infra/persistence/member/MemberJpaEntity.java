package com.pointoftaste.infra.persistence.member;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.SequenceGenerator;
import jakarta.persistence.Table;
import java.time.Instant;
import java.util.Objects;
import java.util.UUID;

@Entity
@Table(name = "members")
public class MemberJpaEntity {

  @Id
  @GeneratedValue(strategy = GenerationType.SEQUENCE, generator = "members_id_seq")
  @SequenceGenerator(name = "members_id_seq", sequenceName = "members_id_seq", allocationSize = 50)
  @Column(name = "id")
  private Long id;

  @Column(name = "public_id", nullable = false, unique = true, updatable = false)
  private UUID publicId;

  @Column(name = "display_name", nullable = false, length = 80)
  private String displayName;

  @Column(name = "created_at", nullable = false, updatable = false)
  private Instant createdAt;

  protected MemberJpaEntity() {}

  public MemberJpaEntity(UUID publicId, String displayName, Instant createdAt) {
    this.publicId = Objects.requireNonNull(publicId, "publicId must not be null");
    this.displayName = Objects.requireNonNull(displayName, "displayName must not be null");
    this.createdAt = Objects.requireNonNull(createdAt, "createdAt must not be null");
  }

  public Long getId() {
    return id;
  }

  public UUID getPublicId() {
    return publicId;
  }

  public String getDisplayName() {
    return displayName;
  }

  public Instant getCreatedAt() {
    return createdAt;
  }
}
